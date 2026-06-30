import streamlit as st
import os
import tempfile
import time
import logging
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

from src.podcast.script_generator_oss import PodcastScriptGeneratorOSS
from src.podcast.text_to_speech import PodcastTTSGenerator
from src.web_scraping.web_scraper import WebScraper
from src.ui.theme import apply_theme, render_hero, render_section_title, render_empty_state, render_footer

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

st.set_page_config(
    page_title="Podsite OSS - AI Podcast Generator",
    page_icon="🎙️",
    layout="wide",
    initial_sidebar_state="expanded"
)

apply_theme()

SPEAKER_EMOJI = {"Speaker 1": "👩", "Speaker 2": "👨", "Speaker 3": "🧑‍💼"}


def init_session_state():
    if 'sources' not in st.session_state:
        st.session_state.sources = []
    if 'script_generator' not in st.session_state:
        st.session_state.script_generator = None
    if 'tts_generator' not in st.session_state:
        st.session_state.tts_generator = None
    if 'web_scraper' not in st.session_state:
        st.session_state.web_scraper = None
    if 'initialized' not in st.session_state:
        st.session_state.initialized = False
    if 'firecrawl_key' not in st.session_state:
        st.session_state.firecrawl_key = _get_secret("FIRECRAWL_API_KEY")
    if 'ollama_url' not in st.session_state:
        st.session_state.ollama_url = _get_secret("OLLAMA_URL", "http://localhost:11434")
    if 'ollama_model' not in st.session_state:
        st.session_state.ollama_model = _get_secret("OLLAMA_MODEL", "llama3.2")


def _get_secret(key: str, default=None):
    """Streamlit Cloud injects secrets via st.secrets; locally we fall back to .env."""
    try:
        if key in st.secrets:
            return st.secrets[key]
    except Exception:
        pass
    return os.getenv(key, default)


def initialize_generators():
    st.session_state.script_generator = PodcastScriptGeneratorOSS(
        ollama_url=st.session_state.ollama_url,
        model_name=st.session_state.ollama_model
    )
    logger.info(f"Using Ollama model: {st.session_state.ollama_model}")

    if st.session_state.initialized:
        return True

    try:
        if st.session_state.tts_generator is None:
            try:
                st.session_state.tts_generator = PodcastTTSGenerator()
                logger.info("TTS Generator initialized successfully")
            except ImportError:
                logger.warning("Kokoro TTS not available. Podcast audio generation will be disabled.")
                st.session_state.tts_generator = None
            except Exception as e:
                logger.error(f"Error initializing TTS: {e}")
                st.session_state.tts_generator = None

        st.session_state.initialized = True
        return True

    except Exception as e:
        st.error(f"❌ Failed to initialize: {str(e)}")
        logger.error(f"Initialization error: {e}")
        return False


def initialize_web_scraper(api_key: str):
    if api_key:
        try:
            st.session_state.web_scraper = WebScraper(api_key)
            st.session_state.firecrawl_key = api_key
            logger.info("Web scraper initialized successfully")
            return True
        except Exception as e:
            logger.error(f"Failed to initialize web scraper: {e}")
            st.error(f"❌ Failed to initialize web scraper: {str(e)}")
            return False
    return False


def _add_scrape_result(result: dict, url: str):
    if result['success'] and result['content']:
        source_info = {
            'name': result['title'],
            'url': url,
            'type': 'Website',
            'content': result['content'],
            'word_count': result['word_count'],
            'added_at': time.strftime("%Y-%m-%d %H:%M")
        }
        st.session_state.sources.append(source_info)
        return True
    return False


def add_url_source(url: str):
    """Single-URL ingestion (kept for the quick-add sidebar field)."""
    if not st.session_state.web_scraper:
        st.error("Web scraper not available. Please add your Firecrawl API key above.")
        return

    with st.spinner(f"Scraping {url}..."):
        try:
            result = st.session_state.web_scraper.scrape_url(url)
            if _add_scrape_result(result, url):
                st.success(f"✅ Added: {result['title']} ({result['word_count']} words)")
            else:
                st.error(f"❌ Failed to scrape URL: {result.get('error', 'No content found')}")
        except Exception as e:
            st.error(f"❌ Error scraping URL: {str(e)}")
            logger.error(f"URL scraping error: {e}")


def add_urls_batch(urls: list[str]):
    """EXTENDED FEATURE 1 — batch-scrape several URLs from one paste box."""
    if not st.session_state.web_scraper:
        st.error("Web scraper not available. Please add your Firecrawl API key above.")
        return

    clean_urls = [u.strip() for u in urls if u.strip()]
    if not clean_urls:
        st.warning("Please enter at least one URL")
        return

    with st.spinner(f"Scraping {len(clean_urls)} URL(s)..."):
        results = st.session_state.web_scraper.scrape_urls(clean_urls)

    added, failed = 0, 0
    for url, result in zip(clean_urls, results):
        if _add_scrape_result(result, url):
            added += 1
        else:
            failed += 1

    if added:
        st.success(f"✅ Added {added} source(s)")
    if failed:
        st.error(f"❌ {failed} URL(s) failed to scrape")


def add_file_sources(uploaded_files):
    """EXTENDED FEATURE 1 — drag-and-drop .txt/.md files as sources."""
    if not uploaded_files:
        return
    added = 0
    for f in uploaded_files:
        try:
            text_content = f.read().decode("utf-8", errors="ignore")
        except Exception as e:
            st.error(f"❌ Could not read {f.name}: {e}")
            continue
        if not text_content.strip():
            continue
        source_info = {
            'name': f.name,
            'url': None,
            'type': 'File',
            'content': text_content,
            'word_count': len(text_content.split()),
            'added_at': time.strftime("%Y-%m-%d %H:%M")
        }
        st.session_state.sources.append(source_info)
        added += 1
    if added:
        st.success(f"✅ Added {added} file source(s)")


def add_text_source(text_content: str, source_name: str):
    if not text_content.strip():
        st.warning("Please enter some text content")
        return

    source_info = {
        'name': source_name,
        'url': None,
        'type': 'Text',
        'content': text_content,
        'word_count': len(text_content.split()),
        'added_at': time.strftime("%Y-%m-%d %H:%M")
    }
    st.session_state.sources.append(source_info)
    st.success(f"✅ Added: {source_name} ({len(text_content.split())} words)")


def remove_source(index: int):
    if 0 <= index < len(st.session_state.sources):
        removed = st.session_state.sources.pop(index)
        st.success(f"✅ Removed: {removed['name']}")
        st.rerun()


def render_sources_sidebar():
    with st.sidebar:
        st.markdown('<div class="main-header">⚙️ Settings</div>', unsafe_allow_html=True)

        st.markdown("#### 🦙 Ollama Settings")
        st.session_state.ollama_url = st.text_input(
            "Ollama URL", value=st.session_state.ollama_url, key="ollama_url_input"
        )
        st.session_state.ollama_model = st.text_input(
            "Ollama Model", value=st.session_state.ollama_model, key="ollama_model_input"
        )

        st.markdown("---")

        st.markdown("#### 🔑 Firecrawl API Key")
        firecrawl_input = st.text_input(
            "Enter Firecrawl API Key",
            value=st.session_state.firecrawl_key,
            type="password",
            help="Required for web scraping. Get your key from https://firecrawl.dev",
            key="firecrawl_input"
        )

        if firecrawl_input != st.session_state.firecrawl_key:
            if st.button("Save API Key", use_container_width=True):
                if initialize_web_scraper(firecrawl_input):
                    st.success("✅ API key saved!")
                    st.rerun()

        st.markdown("---")

        st.markdown("#### 🌐 Quick Add Website")
        url_input = st.text_input(
            "Website URL",
            placeholder="https://example.com/article",
            help="Paste a single URL to scrape content. For multiple URLs, use the Add Sources tab.",
            key="sidebar_url_input"
        )

        if st.button("Add Website", key="sidebar_add_url", use_container_width=True):
            if url_input.strip():
                add_url_source(url_input.strip())
                st.rerun()
            else:
                st.warning("Please enter a URL")

        st.markdown("---")

        st.markdown('<div class="main-header">📚 Sources</div>', unsafe_allow_html=True)

        if st.session_state.sources:
            st.markdown(f'<div class="source-count">{len(st.session_state.sources)} sources</div>', unsafe_allow_html=True)

            for i, source in enumerate(st.session_state.sources):
                with st.container():
                    col1, col2 = st.columns([4, 1])
                    with col1:
                        st.markdown(f'''
                        <div class="source-item">
                            <span class="source-tag">{source['type']}</span>
                            <div class="source-title">{source['name']}</div>
                            <div class="source-meta">{source['word_count']} words</div>
                            <div class="source-meta">{source['added_at']}</div>
                        </div>
                        ''', unsafe_allow_html=True)
                    with col2:
                        if st.button("🗑️", key=f"del_{i}", help="Remove source"):
                            remove_source(i)
        else:
            render_empty_state("No sources added yet", "Add websites, files, or text to generate podcasts")


def generate_podcast(selected_source_name: str, podcast_style: str, podcast_length: str, tone: str, num_speakers: int):
    if not st.session_state.script_generator:
        st.error("Script generator not available")
        return

    source_info = None
    for source in st.session_state.sources:
        if source['name'] == selected_source_name:
            source_info = source
            break

    if not source_info:
        st.error("Source not found")
        return

    try:
        with st.spinner("✍️ Generating podcast script..."):
            podcast_script = st.session_state.script_generator.generate_script_from_text(
                text_content=source_info['content'],
                source_name=source_info['name'],
                podcast_style=podcast_style.lower(),
                target_duration=podcast_length,
                tone=tone,
                num_speakers=num_speakers
            )

            st.success(f"✅ Generated podcast script with {podcast_script.total_lines} dialogue segments!")

        if st.session_state.tts_generator:
            with st.spinner("🎵 Generating podcast audio... This may take several minutes..."):
                try:
                    temp_dir = tempfile.mkdtemp(prefix="podcast_")

                    audio_files = st.session_state.tts_generator.generate_podcast_audio(
                        podcast_script=podcast_script,
                        output_dir=temp_dir,
                        combine_audio=True
                    )

                    st.success(f"✅ Generated {len(audio_files)} audio files!")

                    render_section_title("🎙️ Generated Podcast")
                    for audio_file in audio_files:
                        file_name = Path(audio_file).name

                        if "complete_podcast" in file_name:
                            st.audio(audio_file, format="audio/wav")

                            with open(audio_file, "rb") as f:
                                st.download_button(
                                    label="📥 Download Complete Podcast",
                                    data=f.read(),
                                    file_name=f"complete_podcast_{int(time.time())}.wav",
                                    mime="audio/wav"
                                )

                except Exception as e:
                    st.error(f"❌ Audio generation failed: {str(e)}")
                    logger.error(f"Audio generation error: {e}")
        else:
            st.warning("⚠️ Audio generation not available - TTS not initialized.")

        render_section_title("📝 Generated Podcast Script")

        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("📊 Total Lines", podcast_script.total_lines)
        with col2:
            st.metric("⏱️ Est. Duration", podcast_script.estimated_duration)
        with col3:
            st.metric("📚 Source Type", source_info['type'])
        with col4:
            st.metric("🎙️ Speakers", num_speakers)

        with st.expander("👀 View Complete Script", expanded=True):
            for i, line_dict in enumerate(podcast_script.script, 1):
                speaker, dialogue = next(iter(line_dict.items()))
                speaker_class = "speaker-1" if speaker == "Speaker 1" else ("speaker-2" if speaker == "Speaker 2" else "speaker-3")
                emoji = SPEAKER_EMOJI.get(speaker, "🎙️")
                st.markdown(f'<div class="script-segment {speaker_class}"><strong>{emoji} {speaker}:</strong> {dialogue}</div>', unsafe_allow_html=True)

        script_json = podcast_script.to_json()
        st.download_button(
            label="📥 Download Script (JSON)",
            data=script_json,
            file_name=f"podcast_script_{int(time.time())}.json",
            mime="application/json"
        )

    except Exception as e:
        st.error(f"❌ Podcast generation failed: {str(e)}")
        logger.error(f"Podcast generation error: {e}")


def render_add_sources_tab():
    """EXTENDED FEATURE 1 — Smart Source Hub: text, batch URLs, and file upload."""
    render_section_title("📁 Add Sources", "Bring in content from text, multiple websites at once, or files")

    sub_text, sub_urls, sub_files = st.tabs(["✍️ Paste Text", "🌐 Batch URLs", "📄 Upload Files"])

    with sub_text:
        source_name = st.text_input(
            "Source Name",
            placeholder="e.g., Article Title, Research Notes",
            help="Give your text content a name",
            key="text_source_name"
        )

        text_content = st.text_area(
            "Text Content",
            placeholder="Paste your text here...",
            height=300,
            help="Enter the text content you want to convert into a podcast",
            key="text_source_content"
        )

        if st.button("Add Text Source", use_container_width=True, key="add_text_btn") and text_content.strip():
            name = source_name.strip() if source_name.strip() else f"Text ({time.strftime('%H:%M')})"
            add_text_source(text_content, name)
            st.rerun()

    with sub_urls:
        st.caption("Paste one URL per line to scrape several sources in a single batch.")
        urls_text = st.text_area(
            "Website URLs",
            placeholder="https://example.com/article-one\nhttps://example.com/article-two",
            height=160,
            key="batch_urls_input"
        )
        if st.button("Scrape All URLs", use_container_width=True, key="batch_add_urls"):
            add_urls_batch(urls_text.splitlines())
            st.rerun()

    with sub_files:
        st.caption("Upload one or more .txt or .md files to use as podcast source material.")
        uploaded = st.file_uploader(
            "Drop files here",
            type=["txt", "md"],
            accept_multiple_files=True,
            key="file_uploader"
        )
        if st.button("Add Uploaded Files", use_container_width=True, key="add_files_btn"):
            add_file_sources(uploaded)
            st.rerun()


def render_studio_tab():
    """EXTENDED FEATURE 2 — Podcast Studio with tone control and up to 3 speakers."""
    render_section_title("🎙️ Studio", "Turn a source into a fully produced multi-speaker podcast")

    if not st.session_state.sources:
        render_empty_state("No sources available", 'Add sources in the "Add Sources" tab to generate podcasts!')
    else:
        source_names = [source['name'] for source in st.session_state.sources]
        selected_source = st.selectbox(
            "Select Source",
            source_names,
            help="Choose content to create a podcast from"
        )

        col1, col2 = st.columns(2)
        with col1:
            podcast_style = st.selectbox(
                "Podcast Style",
                ["Conversational", "Interview", "Debate", "Educational"]
            )
        with col2:
            podcast_length = st.selectbox(
                "Duration",
                ["5 minutes", "10 minutes", "15 minutes", "20 minutes"],
                index=1
            )

        col3, col4 = st.columns(2)
        with col3:
            tone = st.selectbox(
                "Tone",
                ["Balanced", "Casual & Fun", "Formal & Professional", "Inspirational"],
                help="Sets the emotional register of the conversation"
            )
        with col4:
            num_speakers = st.selectbox(
                "Speakers",
                [2, 3],
                help="Add a third voice for a panel-style discussion"
            )

        if st.button("🎙️ Generate Podcast", use_container_width=True):
            if selected_source:
                generate_podcast(selected_source, podcast_style, podcast_length, tone, num_speakers)
            else:
                st.warning("Please select a source")


def main():
    init_session_state()

    render_hero("🎙️ Podsite OSS", "Transform Web Content into Engaging Podcasts — Locally with Ollama", badge="Open Source Edition")

    initialize_generators()

    render_sources_sidebar()

    tab1, tab2 = st.tabs(["📋 Add Sources", "🎙️ Studio"])

    with tab1:
        render_add_sources_tab()

    with tab2:
        render_studio_tab()

    render_footer("Podsite OSS — AI-Powered Podcast Generation · Built with Streamlit & Ollama")


if __name__ == "__main__":
    main()
