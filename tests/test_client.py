import hashlib
import hmac
import json
import unittest

from kenyasms import KenyaSmsClient, KenyaSmsError


class KenyaSmsClientTest(unittest.TestCase):
    def test_send_bulk_and_sandbox_header(self) -> None:
        calls = []

        def fake_transport(method, url, headers, body):
            calls.append((method, url, headers, body))
            if url.endswith("/sms/send"):
                return 201, json.dumps({"success": True, "data": {"message_id": "m-1", "status": "queued"}})
            if url.endswith("/verify/start"):
                return 201, json.dumps({"success": True, "data": {"request_id": "v-1", "status": "pending"}})
            return 403, json.dumps({"success": False, "error": {"code": "INSUFFICIENT_SCOPE", "message": "Denied"}})

        client = KenyaSmsClient(api_key="ks_live_demo", sandbox=True, transport=fake_transport)
        res = client.send("MYBRAND", "254712345678", "Hello Nairobi!", idempotency_key="mpesa-001")
        self.assertEqual(res["message_id"], "m-1")
        self.assertEqual(calls[0][1], "https://kenyasms.com/api/v1/sms/send")
        self.assertEqual(calls[0][2]["X-Sandbox-Mode"], "true")

        otp = client.start_verification("0722123456", "VERIFY")
        self.assertEqual(otp["request_id"], "v-1")

        with self.assertRaises(KenyaSmsError) as ctx:
            client.lookup("254712345678")
        self.assertEqual(ctx.exception.status_code, 403)
        self.assertEqual(ctx.exception.code, "INSUFFICIENT_SCOPE")

    def test_webhook_signature_verification(self) -> None:
        body = b'{"event":"sms.delivered"}'
        sig = "sha256=" + hmac.new(b"secret", body, hashlib.sha256).hexdigest()
        self.assertTrue(KenyaSmsClient.verify_webhook_signature(body, sig, "secret"))
        self.assertFalse(KenyaSmsClient.verify_webhook_signature(b'{"event":"bad"}', sig, "secret"))


if __name__ == "__main__":
    unittest.main()
