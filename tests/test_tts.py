from types import SimpleNamespace

from wordflow.tts import SpeechService


def test_missing_engine_explains_instead_of_crashing():
    service = SpeechService.__new__(SpeechService)
    service.available = False
    service.voices = []
    service.error = ""
    service._voice = None
    ok, message = service.speak("apple")
    assert ok is False
    assert "语音" in message


def test_missing_english_voice_is_explicit():
    service = SpeechService.__new__(SpeechService)
    service.available = True
    service.voices = [{"language": "zh-CN", "name": "Hui", "token": object()}]
    service.error = ""
    service._voice = object()
    service.pref = "en-US"
    service.rate = 0
    service.volume = 80
    ok, message = service.speak("apple")
    assert ok is False
    assert "英语" in message


def test_word_and_sentence_share_clear_pace_without_sharing_speech_queue(monkeypatch):
    import win32com.client

    spoken = []
    events = []
    direct = SimpleNamespace(Speak=lambda text, flags: spoken.append((text, flags)))
    file_voice = SimpleNamespace(Speak=lambda text, flags: events.append((text, flags)))
    stream = SimpleNamespace(Open=lambda *_: events.append("open"), Close=lambda: events.append("close"))
    objects = {"SAPI.SpVoice": file_voice, "SAPI.SpFileStream": stream}
    monkeypatch.setattr(win32com.client, "Dispatch", objects.__getitem__)
    service = SpeechService.__new__(SpeechService)
    service.available = True
    service.error = ""
    service.voices = [{"language": "en-US", "token": object()}]
    service._voice = direct
    service.configure("en-US", 0, 80)

    assert service.speak("thought") == (True, "")
    assert service.stop() == (True, "")
    sentence = "A sudden thought made her turn back."
    path, message = service.synthesize(sentence)
    assert path is not None, message
    path.unlink()
    assert spoken == [("thought", 19), ("", 18)]
    assert events == ["open", (sentence, 16), "close"]
    assert direct.Rate == file_voice.Rate == -2
    assert file_voice.AudioOutputStream is stream
    assert not hasattr(direct, "AudioOutputStream")
