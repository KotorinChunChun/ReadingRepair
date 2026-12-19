"""保存済みの判断、音声解析と照会結果を確認待ちの表示用に組み合わせる。"""
from functools import cache

from adjudication import tts_occurrences


def _attach_opinions(question, review):
    providers = {item['provider']: item for item in review.get('providers', [])}
    configuration = review.get('configuration', {})
    for opinion in question.get('opinions', []):
        name = opinion['provider']
        provider = providers.get(name, {})
        fallback = configuration.get(name, {}).get('model', '未記録')
        opinion['model'] = provider.get('model', fallback)
        opinion['http_status'] = provider.get('http_status')


def _attach_pronunciation(question, row, original, phase, artifact):
    question['tts_readings'] = row['tts_readings']
    if row['tts_readings']:
        question['tts_status'] = 'recorded'
        return
    analysis = artifact(phase + '-talk-analysis.json')
    if analysis is None:
        question['tts_status'] = 'not_recorded'
        return
    readings = tts_occurrences(original, analysis, row['surface'])
    question['tts_readings'] = readings
    if analysis.get('supported') is False:
        question['tts_status'] = 'unsupported'
    else:
        question['tts_status'] = 'recalculated' if readings else 'unmapped'


def confirmation_questions(path, settings, original, load):
    # 1回の状態取得の間だけ共有し、再照会や再開後には新しいファイルを読む。
    @cache
    def artifact(name):
        file = path / name
        return load(file) if file.is_file() else None

    questions = []
    for prefix in ('', 'post-'):
        saved = artifact(prefix + 'confirmation-questions.json')
        if saved is not None:
            questions.extend(saved['questions'])

    for prefix in ('', 'post-'):
        saved = artifact(prefix + 'adjudication.json')
        if saved is None:
            continue
        decisions = {row['id']: row for row in saved['decisions']}
        for question in questions:
            row = decisions.get(question['id'])
            if row is None:
                continue
            question['primary_readings'] = row['reference_readings']
            question['primary_model'] = settings['llm_model']
            question['votes'] = row.get('votes', [])
            question['abstentions'] = row.get('abstentions', [])
            after = row.get('phase') == 'after'
            phase = 'after-3' if after else 'before-2'
            _attach_pronunciation(question, row, original, phase, artifact)
            transcript = artifact(phase + '-whisper.json')
            question['whisper_recorded'] = transcript is not None
            recognized = transcript or {}
            question['whisper_text'] = recognized.get('text', '')
            question['asr_provider'] = recognized.get('provider', settings.get('asr_provider', 'local-whisper'))
            question['asr_model'] = recognized.get('model', '')
            review = artifact('post-secondary-review.json' if after else 'secondary-review.json')
            if review is not None:
                _attach_opinions(question, review)
    return questions
