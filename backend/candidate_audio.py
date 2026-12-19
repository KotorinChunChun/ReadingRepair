"""保存した文字起こしから、対象語を含む音声区間を取り出す。"""
import base64
import io
import json
import math
import unicodedata
import wave


def _key(text):
    return ''.join(c for c in unicodedata.normalize('NFKC', text)
                   if not c.isspace() and not unicodedata.category(c).startswith('P'))


def _unique_span(original, surface, transcript):
    word = _key(surface)
    source = _key(original)
    if not word or source.find(word) < 0 or source.find(word) != source.rfind(word):
        return None
    start = transcript.find(word)
    if start >= 0:
        return (start, start + len(word)) if start == transcript.rfind(word) else None

    # 誤読で対象語の表記が変わった場合は両側の一意な文脈を使う。
    left, _, right = source.partition(word)
    left, right = left[-6:], right[:6]
    if len(left) < 3 or len(right) < 3:
        return None
    if any(transcript.find(part) < 0 or transcript.find(part) != transcript.rfind(part)
           or source.find(part) != source.rfind(part) for part in (left, right)):
        return None
    start = transcript.index(left) + len(left)
    end = transcript.index(right)
    if 0 < end - start <= 4 * len(word) + 8:
        return start, end
    return None


def _interval(original, surface, segments, duration):
    if not isinstance(segments, list) or not segments:
        return None
    parts = []
    last = 0
    for segment in segments:
        if not isinstance(segment, dict) or not isinstance(segment.get('text'), str):
            return None
        start, end = segment.get('start'), segment.get('end')
        if not all(type(v) in (int, float) and 0 <= v <= duration + 0.05 for v in (start, end)):
            return None
        if start < last or start >= end or start >= duration:
            return None
        parts.append(_key(segment['text']))
        last = end
    span = _unique_span(original, surface, ''.join(parts))
    if not span:
        return None
    cursor = 0
    hits = []
    for part, segment in zip(parts, segments):
        if part and cursor < span[1] and cursor + len(part) > span[0]:
            hits.append(segment)
        cursor += len(part)
    return max(0, hits[0]['start'] - 0.3), min(duration, hits[-1]['end'] + 0.3)


def clip(path, original, surface):
    if not surface.strip() or surface not in original:
        raise ValueError('原文に含まれる対象語を指定してください。')
    fallback = {'scope': 'full', 'reason': '位置を特定できないため全文を再生します。'}
    try:
        data = json.loads(path.with_name(path.stem + '-whisper.json').read_text(encoding='utf-8-sig'))
    except (OSError, ValueError):
        return fallback
    with wave.open(str(path), 'rb') as audio:
        rate = audio.getframerate()
        duration = audio.getnframes() / rate
        times = _interval(original, surface, data.get('segments'), duration) if isinstance(data, dict) else None
        if not times:
            return fallback
        first, stop = int(times[0] * rate), math.ceil(times[1] * rate)
        stop = min(stop, audio.getnframes())
        if (stop - first) * audio.getsampwidth() * audio.getnchannels() > 8 * 1024 * 1024:
            return fallback
        audio.setpos(first)
        stream = io.BytesIO()
        with wave.open(stream, 'wb') as out:
            out.setparams(audio.getparams())
            out.writeframes(audio.readframes(stop - first))
        return {'scope': 'segment', 'start': first / rate, 'end': stop / rate,
                'wav_base64': base64.b64encode(stream.getvalue()).decode('ascii')}
