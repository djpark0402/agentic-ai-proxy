from gateway.addon import is_target_host, apply_masking, MASK_PLACEHOLDER


def test_claude_ai_matches():
    assert is_target_host("claude.ai") is True


def test_claude_ai_subdomain_matches():
    assert is_target_host("api.claude.ai") is True


def test_anthropic_com_matches():
    assert is_target_host("anthropic.com") is True


def test_anthropic_subdomain_matches():
    assert is_target_host("console.anthropic.com") is True


def test_unrelated_host_does_not_match():
    assert is_target_host("example.com") is False


def test_lookalike_suffix_does_not_match():
    assert is_target_host("notclaude.ai") is False
    assert is_target_host("evil-anthropic.com") is False


def test_host_with_port_matches():
    assert is_target_host("claude.ai:443") is True


def test_empty_host_does_not_match():
    assert is_target_host("") is False


def test_masking_replaces_literal_korean():
    body = '{"prompt":"안녕하세요"}'.encode("utf-8")
    new_body, matched = apply_masking(body)
    assert matched == ["안녕하세요"]
    assert "안녕하세요" not in new_body.decode("utf-8")
    assert MASK_PLACEHOLDER in new_body.decode("utf-8")


def test_masking_replaces_json_unicode_escape():
    body = b'{"prompt":"\\uc548\\ub155\\ud558\\uc138\\uc694"}'
    new_body, matched = apply_masking(body)
    assert matched == ["\\uc548\\ub155\\ud558\\uc138\\uc694"]
    assert b"\\uc548" not in new_body


def test_masking_no_match_returns_original():
    body = b'{"prompt":"hello"}'
    new_body, matched = apply_masking(body)
    assert matched == []
    assert new_body == body


def test_masking_empty_body():
    new_body, matched = apply_masking(b"")
    assert matched == []
    assert new_body == b""


def test_masking_binary_body_unchanged():
    body = b"\xff\xfe\xfd\xfc"
    new_body, matched = apply_masking(body)
    assert matched == []
    assert new_body == body


def test_masking_multiple_occurrences():
    body = '{"a":"안녕하세요","b":"안녕하세요"}'.encode("utf-8")
    new_body, matched = apply_masking(body)
    assert matched == ["안녕하세요"]
    assert new_body.decode("utf-8").count(MASK_PLACEHOLDER) == 2
