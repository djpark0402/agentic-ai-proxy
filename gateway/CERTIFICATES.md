# mitmproxy CA 인증서 구조와 TLS 검증 원리

Guardrail Gateway가 claude.ai 같은 HTTPS 트래픽을 복호화·변조할 수 있도록, 우리는 **자체 Root CA**를 만들어 시스템 신뢰 저장소에 등록했다. 이 문서는 `~/.mitmproxy/` 아래 생성된 파일들이 서로 어떤 관계인지, 브라우저가 어떻게 이 CA를 써서 중간에서 서명된 leaf 인증서를 신뢰하게 되는지 정리한다.

## 1. 기본 개념

| 용어 | 역할 |
|---|---|
| **개인키 (private key)** | 서명을 **만들 때** 쓰는 키. 절대 비공개. 유출 시 신원 위조 가능. |
| **공개키 (public key)** | 서명을 **검증할 때** 쓰는 키. 공개 가능. |
| **인증서 (certificate)** | `공개키 + 신원(CN, SAN, 유효기간 등) + 상위 CA의 서명`으로 구성. |
| **CA (Certificate Authority)** | 인증서를 발급·서명하는 주체. 공인 CA(DigiCert, Let's Encrypt) 또는 자체 CA. |
| **Root CA** | 자기 자신을 자기 개인키로 서명한(self-signed) 최상위 CA. 모든 신뢰 체인의 뿌리. |
| **Leaf 인증서** | Root(또는 중간 CA)가 서명해준 말단 인증서. 실제 서버(CN=claude.ai 등)에 붙음. |

서명은 *"이 공개키의 주인은 정말 X다"*라는 주장을 상위가 보증하는 구조이며, 검증은 상위의 공개키로 서명값을 풀어 일치 여부를 확인하는 과정이다.

## 2. `~/.mitmproxy/` 에 실제로 생성되는 파일

```
~/.mitmproxy/
├── mitmproxy-ca.pem          2847 B  -rw-------   ← private key + cert (PEM)
├── mitmproxy-ca.p12          2383 B  -rw-------   ← private key + cert (PKCS#12)
├── mitmproxy-ca-cert.pem     1172 B  -rw-r--r--   ← cert 공개부만 (PEM)
├── mitmproxy-ca-cert.cer     1172 B  -rw-r--r--   ← cert 공개부만 (동일 내용, .cer)
├── mitmproxy-ca-cert.p12     1035 B  -rw-r--r--   ← cert 공개부만 (PKCS#12)
└── mitmproxy-dhparam.pem      770 B  -rw-r--r--   ← DH 키교환용 수학 파라미터 (인증서 아님)
```

**권한 차이에 주목**: 개인키 포함 파일은 `0600`(소유자만), 공개 cert 파일은 `0644`(누구나 읽기). OS 레벨에서 개인키 유출을 막는 1차 방어선이다.

## 3. 파일 간 관계

```
Root CA의 진짜 원본
┌─────────────────────────────────────────────────┐
│ mitmproxy-ca.pem  /  mitmproxy-ca.p12           │   포맷만 다를 뿐
│   = private key + self-signed cert 를 담은 번들 │   같은 Root CA를 담음
└─────────────────────────────────────────────────┘
                 │
                 │  cert의 "공개 부분"만 추출
                 ▼
┌─────────────────────────────────────────────────┐
│ mitmproxy-ca-cert.pem  (PEM 텍스트)              │
│ mitmproxy-ca-cert.cer  (동일, 확장자만 .cer)      │   세 파일 모두
│ mitmproxy-ca-cert.p12  (PKCS#12 바이너리 번들)    │   같은 공개 인증서
└─────────────────────────────────────────────────┘
                 │
                 ▼
            OS 신뢰 저장소에 등록
            (사용자가 신뢰 설정하는 대상)
```

즉 **공개 cert 세 파일(`*-cert.*`)은 포장만 다른 복사본**이고, 별도의 파일 그룹인 `*-ca.pem / *-ca.p12`에만 개인키가 포함된다.

## 4. 파일별 용도

| 파일 | 내용물 | 쓰는 곳 |
|---|---|---|
| `mitmproxy-ca.pem` | **private key + cert** | mitmproxy 내부에서 leaf 서명 생성 시 사용 |
| `mitmproxy-ca.p12` | **private key + cert** | 위와 동일 내용, PKCS#12 포맷 (Java keystore, 일부 CI 도구) |
| `mitmproxy-ca-cert.pem` | cert만 (공개) | **macOS / Linux 신뢰 저장소 설치 ← 이 프로젝트에서 사용** |
| `mitmproxy-ca-cert.cer` | cert만 (공개, 내용 동일) | `.cer` 확장자를 요구하는 Windows 도구 |
| `mitmproxy-ca-cert.p12` | cert만 (공개, PKCS#12) | iOS 프로필, Windows 인증서 가져오기 마법사 |
| `mitmproxy-dhparam.pem` | DH 키교환 파라미터 | TLS 세션 키 생성 성능 캐시 (인증서와 무관) |

## 5. 포맷 차이 — 같은 내용, 다른 겉포장

- **PEM** (`.pem`): Base64 텍스트. `-----BEGIN CERTIFICATE-----` 헤더. 유닉스 표준.
- **CER** (`.cer`): PEM과 동일하거나 DER(바이너리). Windows 관행상 `.cer` 확장자 선호. 이 프로젝트에선 PEM과 동일 바이트(1172 B).
- **P12 / PFX** (`.p12`): PKCS#12 표준. 인증서와 개인키를 **하나의 암호 보호 번들**로 묶은 바이너리 포맷. iOS 프로필, Windows 가져오기, Java keystore가 이 포맷을 요구.

즉 포맷 선택은 사용하는 OS/도구가 무엇을 받아들이느냐에 따른 편의의 문제다.

## 6. 이 프로젝트에서 쓴 설치 커맨드

```bash
sudo security add-trusted-cert \
  -d -r trustRoot \
  -k /Library/Keychains/System.keychain \
  ~/.mitmproxy/mitmproxy-ca-cert.pem
```

- `-d` : admin domain (`/Library/Keychains/System.keychain`)에 저장
- `-r trustRoot` : **Root CA로 신뢰** (이 CA가 서명한 모든 하위 인증서 자동 신뢰)
- `-k` : 대상 키체인 경로

**오직 `mitmproxy-ca-cert.pem` 만 등록했다는 점이 핵심**이다. 개인키 포함 파일(`ca.pem`, `ca.p12`)은 등록 대상이 아니며, 이유는 §8에서 설명한다.

## 7. 브라우저가 claude.ai를 신뢰하는 실제 절차

```
1. 브라우저 → mitmproxy : CONNECT claude.ai:443
2. mitmproxy 가 즉석에서 leaf 인증서를 만들어 서명:
     subject    = CN=claude.ai, SAN=claude.ai
     issuer     = CN=mitmproxy  (Root CA)
     signature  = mitmproxy-ca.pem 의 private key 로 서명
3. mitmproxy → 브라우저 : 이 leaf 인증서 제시 (TLS handshake)
4. 브라우저 검증 단계 (PKI의 핵심):
     (a) leaf 의 서명값을 떼냄
     (b) "이 서명자 누구?" → issuer = CN=mitmproxy
     (c) 시스템 키체인에서 CN=mitmproxy 를 찾음
          → 있음! (§6 에서 등록했기 때문)
     (d) 키체인에 저장된 Root CA 의 공개키로 leaf 서명을 검증
          → 진짜 mitmproxy-ca.pem private key 로 만들어졌음 확인
     (e) 그 Root CA 가 "trustRoot" 플래그로 "항상 신뢰"되어 있음
          → 체인 완성
5. 브라우저: "OK, 이건 진짜 claude.ai 다" → TLS 세션 수립
6. 이 세션 안에서 오가는 모든 HTTP 요청은 mitmproxy 가 평문으로 읽을 수 있음
   → addon.request / addon.response 훅에서 로깅·마스킹 가능
```

**핵심**: 브라우저는 leaf 만 받지만, leaf 의 서명자가 *"신뢰 저장소에 있는 Root CA"* 라는 걸 확인하면 통과한다. 이 단계 구조가 **신뢰 체인(chain of trust)**.

## 8. 왜 `ca.pem` 이 아니라 `ca-cert.pem` 을 등록했나

`mitmproxy-ca.pem` 에는 **개인키까지 들어있다**. 이것을 시스템 키체인에 등록하면:

- 그 Mac 의 모든 사용자(관리자 포함)가 **CN=mitmproxy 명의로 서명할 권한** 을 얻게 됨
- 탈취 시 공격자가 임의의 도메인용 leaf 를 위조 가능 → 치명적 PKI 사고

공개 인증서만 담긴 `ca-cert.pem` 은 **검증**(signature verification)은 할 수 있지만 **서명 생성**(signing)은 할 수 없다. 따라서 시스템 저장소에는 이쪽만 올리는 것이 정석.

## 9. 왜 leaf 가 아니라 Root 를 등록했나

두 가지 선택지가 있다.

- **leaf 등록**: claude.ai 용 leaf 하나만 신뢰 → 다른 도메인(`anthropic.com`, `google.com`)은 또 등록 필요. leaf 는 만료 시마다 재등록.
- **Root CA 등록**: 한 번 등록으로 **mitmproxy 가 즉석 발급하는 모든 leaf 가 자동 신뢰됨**.

Root 등록 = *"이 CA 가 서명한 모든 인증서를 신뢰한다"* 는 포괄 승인. MITM 프록시의 편의성 전체가 이 포괄성에서 나온다. 동시에 이것이 위험성이기도 하다:

> 같은 이유로 **공용 PC·회사 지급 기기·타인의 기기에는 절대 mitmproxy Root CA 를 설치해서는 안 된다**. 공격자가 그 기기에서 임의 HTTPS 트래픽을 가로챌 수 있는 만능 권한이 된다.

## 10. DH 파라미터는 이 이야기와 무관

`mitmproxy-dhparam.pem` 은 **인증서가 아니다**. TLS handshake 중 Diffie-Hellman 키교환에 사용되는 수학 상수(큰 소수와 제너레이터)를 담은 파일이며, 매번 새로 계산하기엔 비싸서 한 번 만들고 파일로 캐시해둔 것이다. 인증서·CA 체계와 별개의 계층이므로 신뢰 설정이나 등록과 무관하다.

## 11. 세 줄 요약

1. **`mitmproxy-ca.pem` / `.p12`** 는 개인키를 포함한 **Root CA 원본** — mitmproxy 내부용. 절대 외부로 나가면 안 됨.
2. **`mitmproxy-ca-cert.pem` / `.cer` / `.p12`** 는 같은 Root CA 의 **공개 부분만** 담은 세 포맷의 복사본 — 이 중 하나를 OS 신뢰 저장소에 등록.
3. 브라우저는 mitmproxy 가 즉석 발급하는 leaf 의 서명이 등록된 Root CA 로 추적되면 통과 — 이 신뢰 체인 덕분에 HTTPS 트래픽을 평문으로 읽고 변조할 수 있다.

## 관련 파일

- 시퀀스 다이어그램: [`sequence.puml`](./sequence.puml) (Phase 1 ~ 2 참고)
- 마스킹 로직: [`addon.py`](./addon.py)
- 실행 스크립트: [`run.sh`](./run.sh)
