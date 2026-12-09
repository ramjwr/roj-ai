
import os
import threading
from pathlib import Path

from faster_whisper import WhisperModel


SUPPORTED_MEDIA_EXTENSIONS = {
    ".mp3",
    ".wav",
    ".m4a",
    ".mp4",
    ".mov",
    ".avi",
}

# Map RojAI language identifiers to Whisper language codes.
WHISPER_LANGUAGE_MAP = {
    "arabic": "ar",
    "english": "en",
    "sorani": "ku",
    "kurmanji": "ku",
}

_model = None
_model_lock = threading.Lock()


def _get_model_settings():
    """Read and validate Whisper model configuration."""
    model_size = os.getenv(
        "WHISPER_MODEL_SIZE",
        "small"
    ).strip()

    device = os.getenv(
        "WHISPER_DEVICE",
        "cpu"
    ).strip().lower()

    compute_type = os.getenv(
        "WHISPER_COMPUTE_TYPE",
        "int8"
    ).strip().lower()

    download_root = os.getenv(
        "WHISPER_DOWNLOAD_ROOT"
    )

    if not model_size:
        raise ValueError("WHISPER_MODEL_SIZE cannot be empty")

    if device not in {"cpu", "cuda", "auto"}:
        raise ValueError(
            "WHISPER_DEVICE must be cpu, cuda, or auto"
        )

    if not compute_type:
        raise ValueError(
            "WHISPER_COMPUTE_TYPE cannot be empty"
        )

    settings = {
        "model_size": model_size,
        "device": device,
        "compute_type": compute_type,
    }

    if download_root:
        settings["download_root"] = download_root

    return settings


def get_whisper_model():
    """
    Load the Whisper model lazily and reuse it across requests.
    """
    global _model

    if _model is not None:
        return _model

    with _model_lock:
        if _model is not None:
            return _model

        settings = _get_model_settings()
        model_size = settings.pop("model_size")

        try:
            _model = WhisperModel(
                model_size,
                **settings
            )
        except Exception as exc:
            raise RuntimeError(
                f"Unable to load Whisper model '{model_size}'. "
                "Check the model configuration, available memory, "
                "and model download access."
            ) from exc

    return _model


def _resolve_language(language):
    """
    Convert RojAI language identifiers to Whisper language codes.

    None and unknown enable automatic language detection.
    Sorani and Kurmanji both map to Whisper's Kurdish code.
    """
    if language is None:
        return None

    language = str(language).strip().lower()

    if not language or language == "unknown":
        return None

    if language in WHISPER_LANGUAGE_MAP:
        return WHISPER_LANGUAGE_MAP[language]

    # Allow valid two-letter or three-letter language codes.
    if (
        len(language) in (2, 3)
        and language.isalpha()
    ):
        return language

    raise ValueError(
        f"Unsupported Whisper language identifier: {language}"
    )


def _validate_transcription_options(beam_size, vad_filter):
    """Validate transcription parameters."""
    if isinstance(beam_size, bool):
        raise ValueError("beam_size must be a positive integer")

    if not isinstance(beam_size, int) or beam_size < 1:
        raise ValueError("beam_size must be a positive integer")

    if not isinstance(vad_filter, bool):
        raise ValueError("vad_filter must be a boolean")


def transcribe_media(
    file_path,
    language=None,
    beam_size=5,
    vad_filter=True,
):
    """
    Transcribe an audio or video file.

    Args:
        file_path: Path to the media file.
        language: RojAI language identifier or Whisper language code.
        beam_size: Positive integer controlling beam search.
        vad_filter: Whether to filter non-speech sections.

    Returns:
        A dictionary containing detected language, duration,
        transcript, and timestamped segments.
    """
    path = Path(file_path)

    if not path.exists() or not path.is_file():
        raise FileNotFoundError("Media file not found")

    extension = path.suffix.lower()

    if extension not in SUPPORTED_MEDIA_EXTENSIONS:
        raise ValueError(
            f"Unsupported media format: {extension or 'unknown'}"
        )

    _validate_transcription_options(
        beam_size,
        vad_filter
    )

    whisper_language = _resolve_language(language)
    model = get_whisper_model()

    try:
        segments_generator, info = model.transcribe(
            str(path),
            language=whisper_language,
            beam_size=beam_size,
            vad_filter=vad_filter,
        )

        segments = []
        text_parts = []

        for index, segment in enumerate(
            segments_generator,
            start=1
        ):
            segment_text = segment.text.strip()

            segments.append({
                "segment_number": index,
                "start": float(segment.start),
                "end": float(segment.end),
                "text": segment_text,
            })

            if segment_text:
                text_parts.append(segment_text)

        return {
            "filename": path.name,
            "file_type": extension.lstrip("."),
            "detected_language": info.language,
            "language_probability": float(
                info.language_probability
            ),
            "duration": float(info.duration),
            "segments": segments,
            "full_text": " ".join(text_parts),
        }

    except Exception as exc:
        raise RuntimeError(
            f"Unable to transcribe media file '{path.name}'. "
            "Check the media file, FFmpeg installation, "
            "and Whisper configuration."
        ) from exc
