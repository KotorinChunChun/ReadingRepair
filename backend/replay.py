"""履歴の評価用音声を保持し、辞書更新後の試聴用音声だけを別に生成する。"""
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import uuid

from adjudication import width_key
import lab
import tts_backends


def _relevant(snapshot, text):
    source = width_key(text)
    return [[width_key(surface), reading, accent]
            for _, surface, reading, accent in snapshot['table']['rows']
            if width_key(surface) in source]


def _audio(folder):
    for phase, snapshot in (('after-3', 'registered-readings'), ('before-2', 'known-readings')):
        path = folder / (phase + '.wav')
        if path.is_file():
            stat = path.stat()
            return [phase, stat.st_size, stat.st_mtime_ns], folder / (snapshot + '.json')
    return None, None


def inspect(folder, settings, job, text):
    source, baseline = _audio(folder)
    if not source:
        return {'state': 'no_audio'}
    saved = job['settings']
    dictionary = tts_backends.dictionary_path(settings)
    if (saved.get('tts_engine', 'voisona') != settings['tts_engine']
            or tts_backends.dictionary_path(saved).resolve() != dictionary.resolve()):
        return {'state': 'other_dictionary'}
    if not dictionary.is_file():
        return {'state': 'unknown'}
    current = lab.dictionary_snapshot(dictionary, '')
    rows = _relevant(current, text)
    result = {'source': source, 'dictionary_sha256': current['dictionary_sha256']}
    history = folder / 'latest-replay.json'
    if history.is_file():
        replay = lab.load(history)
        name = replay.get('file', '')
        if (replay.get('source') == source and re.fullmatch(r'replay-[a-f0-9]{32}\.wav', name)
                and (folder / name).is_file() and not (folder / name).is_symlink()):
            return {**result, 'state': 'current' if rows == replay['rows'] else 'stale',
                    'path': str(folder / name)}
    if not baseline.is_file():
        return {'state': 'unknown'}
    old = lab.load(baseline)
    if not isinstance(old.get('table', {}).get('rows'), list):
        return {'state': 'unknown'}
    return {**result, 'state': 'current' if _relevant(old, text) == rows else 'stale'}


def regenerate(folder, settings, job, text):
    initial = inspect(folder, settings, job, text)
    if initial['state'] != 'stale':
        return initial
    voice = {key: job['settings'][key] for key in ('voice', 'voice_version') if key in job['settings']}
    engine = tts_backends.create({**settings, **voice})
    output = folder / ('replay-' + uuid.uuid4().hex + '.wav')
    with TemporaryDirectory(dir=folder) as temporary:
        wav = Path(temporary) / 'preview.wav'
        engine.synthesize(text, wav)
        info = lab.wav_info(wav)
        current = lab.dictionary_snapshot(tts_backends.dictionary_path(settings), '')
        if current['dictionary_sha256'] != initial['dictionary_sha256'] or _audio(folder)[0] != initial['source']:
            raise ValueError('生成中に辞書または元音声が変わりました。再度生成してください。')
        wav.rename(output)
    lab.save(folder / 'latest-replay.json', {
        'format': 'readingrepair.replay.v1', 'file': output.name, 'source': initial['source'],
        'dictionary_sha256': current['dictionary_sha256'], 'rows': _relevant(current, text),
        **voice, **info,
    })
    return {**initial, 'state': 'current', 'path': str(output), 'generated': True}
