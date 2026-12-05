"""Vocea ebraica: Piper cu checkpoint-urile Phonikud (licenta necomerciala) si fonemizarea phonikud.

Textul vine cu vocale (WLC) si, unde accentul nu e pe ultima silaba, cu semnul U+05AB (vezi
hebrew.stress_like). phonikud il transforma in foneme IPA, iar Piper le citeste direct.
"""
import json
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
MODELS = os.path.join(HERE, "models", "he")


def _config():
    """Configuratia modelului, cu phoneme_type „text”: Piper 1.8 nu stie „raw”, iar fonemele le dam noi."""
    out = os.path.join(MODELS, "model.piper.json")
    if not os.path.exists(out):
        with open(os.path.join(MODELS, "model.config.json"), encoding="utf-8") as f:
            cfg = json.load(f)
        cfg["phoneme_type"] = "text"
        with open(out, "w", encoding="utf-8") as f:
            json.dump(cfg, f, ensure_ascii=False, indent=1)
    return out


class HebrewVoice:
    def __init__(self, model="model"):
        from piper import PiperVoice
        self.voice = PiperVoice.load(os.path.join(MODELS, model + ".onnx"), config_path=_config())
        self.sr = self.voice.config.sample_rate

    def synth(self, text, length_scale=1.0):
        """Intoarce (semnal float -1..1, frecventa de esantionare)."""
        import phonikud
        from piper import SynthesisConfig
        ids = self.voice.phonemes_to_ids(list(phonikud.phonemize(text)))
        conf = SynthesisConfig(length_scale=length_scale, noise_scale=0.5, noise_w_scale=0.5)
        return np.asarray(self.voice.phoneme_ids_to_audio(ids, conf), dtype=np.float32), self.sr
