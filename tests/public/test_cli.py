import io
import json
import os
import pytest
from muse_bridge import cli


def test_init_creates_only_one_private_configuration_and_no_credentials(tmp_path):
    folder = tmp_path / 'config'
    assert cli.main(['init', 'weixin', '--directory', str(folder)]) == 0
    config = json.loads((folder / 'config.json').read_text(encoding='utf-8'))
    assert config['channel'] == 'weixin' and not (folder / 'secrets.json').exists()
    assert not (folder / 'weixin.json').exists()
    if os.name != 'nt':
        assert (folder.stat().st_mode & 0o777) == 0o700
        assert ((folder / 'config.json').stat().st_mode & 0o777) == 0o600
    assert cli.main(['init', 'weixin', '--directory', str(folder)]) == 2


def test_channel_mismatch_rejected_before_service_or_network(tmp_path, monkeypatch):
    (tmp_path / 'config.json').write_text(json.dumps({'channel': 'other'}), encoding='utf-8')
    monkeypatch.setattr(cli, 'run', lambda *args: pytest.fail('must not start wrong adapter'))
    assert cli.main(['run', 'weixin', '--config', str(tmp_path / 'config.json')]) == 2


def test_status_is_offline(tmp_path):
    cli.initialize('weixin', tmp_path)
    assert cli.main(['status', 'weixin', '--config', str(tmp_path / 'config.json')]) == 0


def test_weixin_qr_flow_persists_confirmed_credentials_without_printing_tokens(tmp_path, monkeypatch, capsys):
    pytest.importorskip('qrcode')
    from muse_weixin_bridge import protocol

    cli.initialize('weixin', tmp_path)
    replies = iter([
        {'qrcode': 'offline-code', 'qrcode_img_content': 'https://example.invalid/qr'},
        {'status': 'confirmed', 'bot_token': 'offline-bot-placeholder', 'ilink_bot_id': 'bot', 'ilink_user_id': 'owner'},
    ])
    monkeypatch.setattr(protocol, 'call', lambda *args, **kwargs: next(replies))
    cli.weixin_login(tmp_path / 'config.json')
    value = json.loads((tmp_path / 'weixin.json').read_text(encoding='utf-8'))
    assert value['token'] == 'offline-bot-placeholder' and value['user_id'] == 'owner'
    assert 'offline-bot-placeholder' not in capsys.readouterr().out
    with pytest.raises(cli.ConfigurationError):
        cli.weixin_login(tmp_path / 'config.json')


def test_qr_ascii_renderer_is_available_when_weixin_extra_is_installed():
    qrcode = pytest.importorskip('qrcode')
    qr = qrcode.QRCode(border=2)
    qr.add_data('https://example.invalid/qr')
    qr.make(fit=True)
    output = io.StringIO()
    qr.print_ascii(out=output, invert=True)
    assert output.getvalue().strip()
