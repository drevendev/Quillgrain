"""This offline fixture counts links as seven units. No real platform policy is implied."""
import json
import re
import pytest
from quillgrain.cli import main
from quillgrain.destination import check
from quillgrain.io import QGError, sha, write_json

GAME = 'https://game.example/a'
NEWS = 'https://updates.example/very/long/route'
POST = f'Маяк 🌊 #тест\r\n{GAME}\n{NEWS}'.encode()
BRIEF = dict(policy='fixture', version='1', limit=30, required_links={'game': GAME, 'news': NEWS})


def counter(raw):
    text = raw.decode()
    tokens = re.findall(r'https://\S+', text)
    links = {k:v for k,v in BRIEF['required_links'].items() if v in tokens}
    return dict(policy='fixture', version='1', draft_sha256=sha(raw), links=links,
                measured=len(re.sub(r'https://\S+', 'x'*7, text)))


@pytest.mark.parametrize('delta,expected', [(-1, 'PASS'), (0, 'PASS'), (1, 'FAIL')])
def test_exact_destination_boundary(delta, expected):
    post = b'!' * (delta+1) + POST
    result = check(post, BRIEF, counter(post))
    assert result['status'] == expected
    assert result['measured'] == result['limit'] + delta
    assert result['draft_sha256'] == sha(post)


def test_wrong_role_stale_body_and_policy_never_pass(tmp_path, capsys):
    for draft in (POST.split(b'\nhttps://updates')[0], POST.replace(b'\r', b''), POST+b'!'):
        assert check(draft, BRIEF, counter(POST))['status'] == 'PENDING'
    assert check(POST, BRIEF, {**counter(POST), 'version':'2'})['measured'] is None
    assert check(POST, BRIEF, {**counter(POST), 'links':{'game':NEWS}})['status'] == 'FAIL'
    with pytest.raises(QGError):
        check(POST, BRIEF, {**counter(POST), 'measured':False})
    post = tmp_path / 'draft'
    post.write_bytes(POST)
    write_json(tmp_path / 'brief', BRIEF)
    write_json(tmp_path / 'count', counter(POST))
    args = ['destination','--draft',str(post),'--brief',str(tmp_path / 'brief')]
    assert main(args) == 1
    assert json.loads(capsys.readouterr().out)['status'] == 'PENDING'
    args += ['--report',str(tmp_path / 'count')]
    assert main(args) == 0
    assert 'game.example' not in capsys.readouterr().out
    post.write_bytes(POST + b'!')
    assert main(args) == 1
