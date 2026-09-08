"""사내 프록시(SSL 검사) 환경에서의 TLS 신뢰 설정.

금융사 등 사내망은 HTTPS 를 중간에서 복호화·재서명하는 경우가 많다. 이때
파이썬은 사내 루트 인증서를 모르기 때문에 다음 에러가 난다.

    SSLError: certificate verify failed: self-signed certificate in certificate chain

윈도우/맥의 인증서 저장소에는 사내 인증서가 이미 등록돼 있으므로,
truststore 로 OS 저장소를 쓰게 하면 해결된다.
"""
from __future__ import annotations

import os


def setup() -> str:
    """TLS 신뢰 설정을 적용하고, 무엇을 했는지 설명 문자열로 반환."""
    bundle = os.environ.get("REQUESTS_CA_BUNDLE") or os.environ.get("CURL_CA_BUNDLE")
    if bundle:
        return f"CA 번들 사용: {bundle}"

    try:
        import truststore
    except ImportError:
        return ("OS 인증서 저장소 미사용 (truststore 없음). 사내망에서 SSL 에러가 나면 "
                "'python -m pip install truststore' 를 실행하세요.")

    truststore.inject_into_ssl()
    return "OS 인증서 저장소 사용 (truststore)"
