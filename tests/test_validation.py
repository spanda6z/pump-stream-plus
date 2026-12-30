import unittest

from bot.services.validation import (
    is_valid_pump_fun_url,
    is_valid_solana_address,
    is_valid_telegram_username,
)


class PumpFunUrlValidationTests(unittest.TestCase):
    def test_accepts_canonical_and_subdomain_urls(self):
        self.assertTrue(is_valid_pump_fun_url("https://pump.fun/coin/abc123"))
        self.assertTrue(is_valid_pump_fun_url("https://www.pump.fun/coin/abc123"))

    def test_rejects_http_and_lookalike_hosts(self):
        self.assertFalse(is_valid_pump_fun_url("http://pump.fun/coin/abc123"))
        self.assertFalse(is_valid_pump_fun_url("https://pump.fun.example.com/coin/abc123"))
        self.assertFalse(is_valid_pump_fun_url("https://notpump.fun/coin/abc123"))

    def test_rejects_userinfo_and_nonstandard_ports(self):
        self.assertFalse(is_valid_pump_fun_url("https://attacker@pump.fun/coin/abc123"))
        self.assertFalse(is_valid_pump_fun_url("https://pump.fun:8443/coin/abc123"))

    def test_rejects_malformed_and_oversized_values(self):
        self.assertFalse(is_valid_pump_fun_url("not a url"))
        self.assertFalse(is_valid_pump_fun_url(" https://pump.fun/coin/abc123"))
        self.assertFalse(is_valid_pump_fun_url("https://pump.fun/coin/abc123 "))
        self.assertFalse(is_valid_pump_fun_url("https://pump.fun:bad/coin/abc123"))
        self.assertFalse(is_valid_pump_fun_url("https://pump.fun/" + "a" * 600))

    def test_validates_solana_public_keys(self):
        self.assertTrue(is_valid_solana_address("11111111111111111111111111111111"))
        self.assertFalse(is_valid_solana_address("not-a-wallet"))
        self.assertFalse(is_valid_solana_address("0" * 32))
        self.assertFalse(is_valid_solana_address("1" * 31))

    def test_validates_telegram_usernames(self):
        self.assertTrue(is_valid_telegram_username("PumpStreamSupport"))
        self.assertTrue(is_valid_telegram_username("team_12345"))
        self.assertFalse(is_valid_telegram_username("abc"))
        self.assertFalse(is_valid_telegram_username("bad-name"))
        self.assertFalse(is_valid_telegram_username("12345"))


if __name__ == "__main__":
    unittest.main()
