# KenyaSMS Python SDK (`kenyasms`)

Official zero-dependency Python 3.9+ SDK for **[KenyaSMS](https://kenyasms.com)** — send [Bulk SMS in Kenya](https://kenyasms.com/channels/bulk-sms), [24/7 OTP verification codes](https://kenyasms.com/channels/otp), automated M-Pesa payment confirmations, and Kenyan phone number lookups across **Safaricom**, **Airtel Kenya**, and **Telkom Kenya**.

- **REST API Docs:** [https://kenyasms.com/api-documentation](https://kenyasms.com/api-documentation)
- **OpenAPI 3.1 Spec:** [https://kenyasms.com/openapi.yaml](https://kenyasms.com/openapi.yaml)
- **Pricing Model:** [https://kenyasms.com/pricing](https://kenyasms.com/pricing) (zero setup fees, M-Pesa top-ups from KES 1,000, non-expiring credits, automatic KRA eTIMS invoicing)

## Install

```bash
pip install git+https://github.com/sylumx/kenyasms-python.git
```

## Quickstart

```python
import os
from kenyasms import KenyaSmsClient

client = KenyaSmsClient(
    api_key=os.environ["KENYASMS_API_KEY"],
    sandbox=False,  # set True for X-Sandbox-Mode: true testing
)

res = client.send(
    sender_id="MYBRAND",
    recipient="254712345678",
    message="Asante! Payment of KES 1,500 received (Ref QK84X92L).",
    message_type="transactional",
    idempotency_key="mpesa-QK84X92L",
)
print(res["message_id"])
```

## Bulk SMS & Managed OTP Verification

```python
client.send_bulk(
    sender_id="MYBRAND",
    recipients=["254712345678", "254722000111"],
    message="Monthly statement ready on your SACCO portal.",
    message_type="promotional",
)

started = client.start_verification("0722123456", "VERIFY")
check = client.check_verification(started["request_id"], "123456")
```

## Running Tests

```bash
python3 -m unittest discover -s tests -v
```

## License

Apache-2.0 — maintained by [Webzilla Creators](https://kenyasms.com/about) in Nairobi, Kenya.
