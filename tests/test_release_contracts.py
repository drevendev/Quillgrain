"""Synthetic acceptance probes for the stable contracts."""
import copy
from pathlib import Path
import pytest
from quillgrain import evaluation, editorial
from quillgrain.compose import compile_context, POLICY, reference
from quillgrain.corpus import inventory, prepare
from quillgrain.io import QGError, read_json, write_json, sha
from quillgrain.skills import skill_members
from quillgrain.skill_profiles import build
from quillgrain.portable_context import load_mode
from test_corpus import config


def test_reauthorize_before_read_and_require_migration(tmp_path, pack, monkeypatch):
    root = tmp_path / 'source'
    root.mkdir()
    raw = b'Own.\n\n> Other.\nOther still.\n\nEnd.'
    (root / 'old.md').write_bytes(raw)
    cfg = config(root, pack)
    inventory(cfg, tmp_path / 'inv')
    item, = read_json(tmp_path / 'inv')['items']
    item['selection'] = 'reference'
    assert [r['start_line'] for r in item['ranges']] == [1, 6]
    dest = tmp_path / 'out'
    cfg['roots'][0]['include_files'] = ['other.md']
    with monkeypatch.context() as m:
        original = Path.read_bytes
        def spy(path):
            assert not path.is_relative_to(root)
            return original(path)
        m.setattr(Path, 'read_bytes', spy)
        with pytest.raises(QGError, match='NOT_ALLOWLISTED'):
            prepare([item], cfg, dest)
        cfg['roots'][0]['include_files'] = ['old.md']
        with pytest.raises(QGError, match='MIGRATION_REQUIRED'):
            prepare([{**item, 'extraction_profile':'qg-narration-nfc-v1'}], cfg, dest)
    assert not dest.exists()
    dest.mkdir()
    link = dest / (item['id'] + '.txt')
    try:
        link.symlink_to(root / 'old.md')
    except OSError:
        # Windows without symlink privileges still exercises an occupied hardlink.
        import os
        os.link(root / 'old.md', link)
    with pytest.raises(QGError, match='OUTPUT_ALREADY_EXISTS'):
        prepare([item], cfg, dest)
    assert (root / 'old.md').read_bytes() == raw


def test_active_scope_conflict_and_optional_unicode_budget(pack, save):
    req = copy.deepcopy(pack['rules'][1])
    req.update(id='req', enforcement='required_literal', parameters={'literal':'ЛЁД'},
               scope={'channel':'dialogue','characters':['white']})
    forbid = {**req,'id':'deny','enforcement':'forbidden_literal'}
    pack['rules'] = [req, forbid]
    for scope in ({'languages':['en']}, {'registers':['fiction_narration']}, {'tags':['shop']}):
        forbid['scope'] = scope
        compile_context(save(pack))
    with pytest.raises(QGError, match='MANDATORY_CONFLICT') as error:
        compile_context(save(pack), tags=['shop'])
    assert set(error.value.details.values()) == {'req','deny'}
    req.update(kind='preference', enforcement='human_review', required=False, instruction='Уточни 🦉')
    req.pop('parameters')
    pack.update(rules=[req], examples=[])
    folder = save(pack)
    with pytest.raises(QGError, match='BUDGET_EXCEEDED'):
        compile_context(folder, max_chars=len(POLICY)-1)
    ctx, _ = compile_context(folder, max_chars=len(POLICY))
    assert ctx['rules_omitted'] == [{'id':'req','reason':'budget'}]
    ctx, _ = compile_context(folder, target='patchpitch-legacy', max_chars=5000)
    assert ctx['budget']['max_codepoints'] == 1200
    assert len(ctx['prompt_payload']) == ctx['budget']['used_codepoints'] and '🦉' in ctx['prompt_payload']


def test_review_sets_are_grouped_anonymously_and_never_reused(tmp_path, pack, save):
    ctx, _ = compile_context(save(pack))
    write_json(tmp_path / 'context.json', ctx)
    write_json(tmp_path / 'cases/a.json', dict(id='unseen', brief='Fictional tide.', baseline='Neutral',
                                              contexts={'B1':'../context.json','B2':'../context.json'}))
    runs = tmp_path / 'runs'
    evaluation.prepare(tmp_path / 'cases', runs)
    raw = tmp_path / 'response'
    raw.write_bytes(b'Fixture only.')
    for arm, status in zip(('B0','B1','B2'), ('LIVE','FAILED','MOCK')):
        evaluation.record(runs/'unseen'/arm/'run.json', raw, surface='fixture', model='fixture',
                          session=arm, independence='synthetic declaration only', status=status)
    report = evaluation.report(runs, tmp_path/'first')
    assert report['complete_live_groups'] == 0
    blind = read_json(tmp_path/'first/blind/groups.json')
    assert blind['groups'] == [{'id':1,'complete':False,'files':['sample-01.md']}]
    assert blind['review_set_id'] == report['review_set_id']
    assert read_json(tmp_path/'first/review-key.private.json')[0]['raw_output_hash'] == sha(raw.read_bytes())
    assert evaluation.report(runs, tmp_path/'second')['review_set_id'] != blind['review_set_id']
    path = runs/'unseen/B1/run.json'
    write_json(path, {**read_json(path), 'context_build_id':'0'*64})
    with pytest.raises(QGError, match='CONTEXT_RUN_MISMATCH'):
        evaluation.report(runs, tmp_path/'third')


@pytest.mark.parametrize('language,text', [('ru', '# Лови.\n*Тяни. Достань.*'), ('en', '# Cast.\n*Pull. Land.*')])
def test_selected_review_rule_reaches_every_writing_surface(language, text, pack, save, tmp_path):
    rule = pack['rules'][0]
    rule.update(id='caption', required=True, instruction='Reject a single pitch chopped into three beats.')
    pack['permissions'].update(approved_model_hosts=['codex'], public_redistribution=False)
    path = save(pack)
    ctx, lock = compile_context(path, language=language, model_host='codex', target='codex')
    members = skill_members(ctx, lock, agent='codex')
    recipe = dict(schema_version='quillgrain.skill-recipe/v1', profile='Sample', skill_name='sample',
                  description='Edit copy.', display_name='Sample', short_description='Edit captions',
                  deployment_id='sample.deploy', deployment_version='0.1.0', visibility='private',
                  language=language, default_register='essay', registers={'essay':'Essay'},
                  max_chars=8000, source_profiles=[reference(pack)], hosts={'codex':{}})
    write_json(tmp_path/'recipe.json', recipe)
    build(tmp_path/'recipe.json', path, {}, tmp_path/'portable')
    root = tmp_path/'portable/codex/sample'
    for mode in (ctx, load_mode(root, 'essay', 'codex')):
        assert rule['instruction'] in mode['prompt_payload']
        review = editorial.review_list(text, mode)
        assert review['draft_sha256'] == sha(text.encode())
        assert any(i['rule_id']=='caption' and i['status']=='NOT_REVIEWED' for i in review['items'])
    for skill in (members['SKILL.md'], (root/'SKILL.md').read_bytes()):
        assert b'preserve the\noriginal separately' in skill and b'complete final text' in skill
