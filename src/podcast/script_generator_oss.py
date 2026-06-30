import logging
import json
import requests
from typing import List, Dict, Any
from dataclasses import dataclass

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class PodcastScript:
    """Represents a podcast script with metadata"""
    script: List[Dict[str, str]]
    source_document: str
    total_lines: int
    estimated_duration: str

    def get_speaker_lines(self, speaker: str) -> List[str]:
        return [item[speaker] for item in self.script if speaker in item]

    def to_json(self) -> str:
        return json.dumps({
            'script': self.script,
            'metadata': {
                'source_document': self.source_document,
                'total_lines': self.total_lines,
                'estimated_duration': self.estimated_duration
            }
        }, indent=2)


class PodcastScriptGeneratorOSS:
    def __init__(self, ollama_url: str = "http://localhost:11434", model_name: str = "llama3.2"):
        self.ollama_url = ollama_url
        self.model_name = model_name
        logger.info(f"Podcast script generator initialized with Ollama model: {model_name}")

    def _call_ollama(self, prompt: str) -> str:
        """Call Ollama API with the given prompt"""
        try:
            response = requests.post(
                f"{self.ollama_url}/api/generate",
                json={
                    "model": self.model_name,
                    "prompt": prompt,
                    "stream": False,
                    "options": {
                        "temperature": 0.7,
                        "top_p": 0.9,
                        "max_tokens": 4000
                    }
                },
                timeout=300
            )
            response.raise_for_status()
            return response.json()["response"]
        except requests.exceptions.RequestException as e:
            logger.error(f"Ollama API call failed: {e}")
            raise Exception(f"Failed to call Ollama API: {e}")
        except KeyError as e:
            logger.error(f"Unexpected response format from Ollama: {e}")
            raise Exception(f"Unexpected response format from Ollama: {e}")

    def generate_script_from_text(
        self,
        text_content: str,
        source_name: str = "Text Input",
        podcast_style: str = "conversational",
        target_duration: str = "10 minutes",
        tone: str = "Balanced",
        num_speakers: int = 2
    ) -> PodcastScript:

        logger.info("Generating podcast script from text input using Ollama")

        script_data = self._generate_conversation_script(
            text_content,
            podcast_style,
            target_duration,
            tone,
            num_speakers
        )

        podcast_script = PodcastScript(
            script=script_data['script'],
            source_document=source_name,
            total_lines=len(script_data['script']),
            estimated_duration=target_duration
        )

        logger.info(f"Generated script with {podcast_script.total_lines} lines")
        return podcast_script

    def _generate_conversation_script(
        self,
        document_content: str,
        podcast_style: str,
        target_duration: str,
        tone: str = "Balanced",
        num_speakers: int = 2
    ) -> Dict[str, Any]:

        style_prompts = {
            "conversational": "Create a natural, friendly conversation between two hosts discussing the document. They should build on each other's points and occasionally ask clarifying questions.",
            "educational": "Create an educational discussion where one speaker explains concepts and the other asks thoughtful questions to help clarify complex topics for listeners.",
            "interview": "Create an interview format where Speaker 1 acts as the interviewer asking questions and Speaker 2 provides detailed explanations from the document.",
            "debate": "Create a thoughtful discussion where speakers present different perspectives on the topics, maintaining respect while exploring various viewpoints."
        }

        style_instruction = style_prompts.get(podcast_style, style_prompts["conversational"])

        duration_guidelines = {
            "5 minutes": "Keep the conversation concise, focusing on 3-4 main points with brief explanations.",
            "10 minutes": "Cover the key topics thoroughly with good explanations and examples.",
            "15 minutes": "Provide comprehensive coverage with detailed discussions and multiple examples.",
            "20 minutes": "Create an in-depth exploration with extensive analysis and supporting details."
        }

        duration_guide = duration_guidelines.get(target_duration, duration_guidelines["10 minutes"])

        tone_prompts = {
            "Balanced": "Keep the tone balanced and natural.",
            "Casual & Fun": "Keep the tone light, witty and casual, with occasional humor.",
            "Formal & Professional": "Keep the tone formal, precise and professional, as in a business briefing.",
            "Inspirational": "Keep the tone upbeat and inspirational, motivating the listener.",
        }
        tone_instruction = tone_prompts.get(tone, tone_prompts["Balanced"])

        speaker_names = [f"Speaker {i}" for i in range(1, max(2, min(num_speakers, 3)) + 1)]
        speakers_label = ", ".join(f"'{s}'" for s in speaker_names)

        prompt = f"""Using the following document, create a podcast script for {len(speaker_names)} speakers: {speakers_label}.

STYLE GUIDELINES:
{style_instruction}

TONE GUIDELINES:
{tone_instruction}

DURATION GUIDELINES:
{duration_guide}

CONVERSATION RULES:
1. Each speaker should speak for 2-4 sentences maximum before alternating
2. The conversation should flow naturally with smooth transitions
3. Use engaging, conversational language that's easy to understand
4. Include brief introductions at the start and wrap-up at the end
5. Break down complex concepts into digestible explanations
6. Maintain professional grammar and punctuation throughout
7. Make it engaging for listeners who haven't read the document
8. Rotate speaking turns across all {len(speaker_names)} speakers, not just the first two

RESPONSE FORMAT:
Respond with a valid JSON object containing a 'script' array. Each array element should be an object with one of {speakers_label} as the key and their dialogue as the value.

Example format:
{{
  "script": [
    {{"Speaker 1": "Welcome everyone to our podcast! Today we're diving into some fascinating insights from this document..."}},
    {{"Speaker 2": "Thanks for having me! I'm really excited to discuss this topic. The first thing that caught my attention was..."}}
  ]
}}

DOCUMENT CONTENT:
{document_content[:8000]}

Generate an engaging {target_duration} podcast script now:"""

        try:
            response = self._call_ollama(prompt)
            json_start = response.find('{')
            json_end = response.rfind('}') + 1
            if json_start == -1 or json_end == 0:
                raise json.JSONDecodeError("No JSON object found in response", response, 0)
            script_data = json.loads(response[json_start:json_end])

            if 'script' not in script_data or not isinstance(script_data['script'], list):
                raise ValueError("Invalid script format returned by LLM")

            validated_script = self._validate_and_clean_script(script_data['script'], speaker_names)

            return {'script': validated_script}

        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse Ollama response as JSON: {e}")
            response_clean = response.strip()
            if response_clean.startswith('```json'):
                response_clean = response_clean[7:-3]
            elif response_clean.startswith('```'):
                response_clean = response_clean[3:-3]

            try:
                script_data = json.loads(response_clean)
                validated_script = self._validate_and_clean_script(script_data['script'], speaker_names)
                return {'script': validated_script}
            except:
                raise ValueError(f"Could not parse Ollama response as valid JSON: {response}")

        except Exception as e:
            logger.error(f"Error generating script: {str(e)}")
            raise

    def _validate_and_clean_script(self, script: List[Dict[str, str]], speaker_names: List[str] = None) -> List[Dict[str, str]]:
        speaker_names = speaker_names or ["Speaker 1", "Speaker 2"]
        cleaned_script = []
        turn_index = 0
        for item in script:
            if not isinstance(item, dict) or len(item) != 1:
                continue

            speaker, dialogue = next(iter(item.items()))
            speaker = speaker.strip()

            if speaker not in speaker_names:
                matched = None
                for name in speaker_names:
                    digit = name.split(" ")[-1]
                    if digit in speaker or digit.lower() in speaker.lower():
                        matched = name
                        break
                speaker = matched or speaker_names[turn_index % len(speaker_names)]

            dialogue = dialogue.strip()
            if not dialogue:
                continue
            if not dialogue.endswith(('.', '!', '?')):
                dialogue += '.'

            cleaned_script.append({speaker: dialogue})
            turn_index += 1

        if len(cleaned_script) < 2:
            raise ValueError("Generated script is too short or invalid")

        return cleaned_script

    def check_ollama_connection(self) -> bool:
        """Check if Ollama is running and the model is available"""
        try:
            response = requests.get(f"{self.ollama_url}/api/tags", timeout=5)
            response.raise_for_status()
            models = response.json().get("models", [])
            model_names = [model["name"] for model in models]
            
            if self.model_name not in model_names:
                logger.warning(f"Model {self.model_name} not found. Available models: {model_names}")
                return False
            
            logger.info(f"Ollama connection successful. Model {self.model_name} is available.")
            return True
        except requests.exceptions.RequestException as e:
            logger.error(f"Ollama connection failed: {e}")
            return False
