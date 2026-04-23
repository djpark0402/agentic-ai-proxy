from gateway.addon import is_target_host, apply_masking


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


def test_chatgpt_com_matches():
    assert is_target_host("chatgpt.com") is True


def test_chatgpt_subdomain_matches():
    assert is_target_host("api.chatgpt.com") is True


def test_openai_com_matches():
    assert is_target_host("openai.com") is True


def test_openai_subdomain_matches():
    assert is_target_host("api.openai.com") is True


def test_gemini_google_com_matches():
    assert is_target_host("gemini.google.com") is True


def test_aistudio_google_com_matches():
    assert is_target_host("aistudio.google.com") is True


def test_generativelanguage_googleapis_com_matches():
    assert is_target_host("generativelanguage.googleapis.com") is True


def test_google_com_alone_does_not_match():
    assert is_target_host("google.com") is False
    assert is_target_host("www.google.com") is False
    assert is_target_host("mail.google.com") is False


def test_googleapis_com_alone_does_not_match():
    assert is_target_host("googleapis.com") is False
    assert is_target_host("storage.googleapis.com") is False


def test_llm_lookalike_suffix_does_not_match():
    assert is_target_host("evil-chatgpt.com") is False
    assert is_target_host("notopenai.com") is False


def test_host_with_port_matches():
    assert is_target_host("claude.ai:443") is True


def test_empty_host_does_not_match():
    assert is_target_host("") is False


def test_mask_korean_name_hong_gildong():
    body = "홍길동".encode("utf-8")
    new_body, matched = apply_masking(body)
    assert matched == ["홍길동"]
    assert new_body.decode("utf-8") == "홍**"


def test_mask_ssn():
    body = b"800101-0000000"
    new_body, matched = apply_masking(body)
    assert matched == ["800101-0000000"]
    assert new_body == b"80****-*******"


def test_mask_mobile_phone_010():
    body = b"010-1234-5678"
    new_body, matched = apply_masking(body)
    assert matched == ["010-1234-5678"]
    assert new_body == b"010-***-****"


def test_mask_mobile_phone_011_3digit_middle():
    body = b"011-234-5678"
    new_body, matched = apply_masking(body)
    assert matched == ["011-234-5678"]
    assert new_body == b"011-***-****"


def test_mask_combined_sentence():
    body = "홍길동 800101-0000000 전화번호 010-1234-5678".encode("utf-8")
    new_body, matched = apply_masking(body)
    assert new_body.decode("utf-8") == "홍** 80****-******* 전화번호 010-***-****"
    assert "홍길동" in matched
    assert "800101-0000000" in matched
    assert "010-1234-5678" in matched


def test_mask_no_match_returns_original():
    body = b'{"prompt":"hello world"}'
    new_body, matched = apply_masking(body)
    assert matched == []
    assert new_body == body


def test_mask_empty_body():
    new_body, matched = apply_masking(b"")
    assert matched == []
    assert new_body == b""


def test_mask_binary_body_unchanged():
    body = b"\xff\xfe\xfd\xfc"
    new_body, matched = apply_masking(body)
    assert matched == []
    assert new_body == body


def test_mask_landline_not_matched():
    # 지역번호(02)는 휴대폰 패턴에 매치되지 않아야 함
    body = b"02-1234-5678"
    new_body, matched = apply_masking(body)
    assert matched == []
    assert new_body == body


def test_mask_keyword_jeonhwabeonho_not_masked():
    # "전화번호" 같은 3자 한글 키워드는 마스킹 대상이 아님
    body = "전화번호".encode("utf-8")
    new_body, matched = apply_masking(body)
    assert matched == []
    assert new_body == body
