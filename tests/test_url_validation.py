import socket
import unittest
from unittest.mock import patch

from url_validation import InvalidURLException, validate_and_normalize_url


class ValidateAndNormalizeUrlTests(unittest.TestCase):
    @patch('url_validation.socket.getaddrinfo')
    def test_defaults_to_http_for_public_domain(self, mock_getaddrinfo):
        mock_getaddrinfo.return_value = [
            (socket.AF_INET, socket.SOCK_STREAM, 6, '', ('93.184.216.34', 0))
        ]

        normalized = validate_and_normalize_url('example.com')

        self.assertEqual(normalized, 'http://example.com')

    @patch('url_validation.socket.getaddrinfo')
    def test_accepts_https_and_normalizes_hostname(self, mock_getaddrinfo):
        mock_getaddrinfo.return_value = [
            (socket.AF_INET6, socket.SOCK_STREAM, 6, '', ('2606:2800:220:1:248:1893:25c8:1946', 0, 0, 0))
        ]

        normalized = validate_and_normalize_url('HTTPS://Example.com/status')

        self.assertEqual(normalized, 'https://example.com/status')

    def test_rejects_private_ipv4_address(self):
        with self.assertRaises(InvalidURLException) as ctx:
            validate_and_normalize_url('http://192.168.0.1')

        self.assertIn('disallowed IP address', str(ctx.exception))

    @patch('url_validation.socket.getaddrinfo')
    def test_rejects_loopback_hostname(self, mock_getaddrinfo):
        mock_getaddrinfo.return_value = [
            (socket.AF_INET, socket.SOCK_STREAM, 6, '', ('127.0.0.1', 0))
        ]

        with self.assertRaises(InvalidURLException) as ctx:
            validate_and_normalize_url('http://localhost')

        self.assertIn('disallowed IP address', str(ctx.exception))

    def test_rejects_loopback_ipv6_literal(self):
        with self.assertRaises(InvalidURLException) as ctx:
            validate_and_normalize_url('http://[::1]')

        self.assertIn('disallowed IP address', str(ctx.exception))

    def test_rejects_non_http_scheme(self):
        with self.assertRaises(InvalidURLException) as ctx:
            validate_and_normalize_url('ftp://example.com')

        self.assertIn('scheme must be http or https', str(ctx.exception))

    @patch('url_validation.socket.getaddrinfo')
    def test_rejects_unexpected_port(self, mock_getaddrinfo):
        mock_getaddrinfo.return_value = [
            (socket.AF_INET, socket.SOCK_STREAM, 6, '', ('93.184.216.34', 0))
        ]

        with self.assertRaises(InvalidURLException) as ctx:
            validate_and_normalize_url('http://example.com:8080')

        self.assertIn('default port', str(ctx.exception))

    @patch('url_validation.socket.getaddrinfo')
    def test_allows_default_https_port(self, mock_getaddrinfo):
        mock_getaddrinfo.return_value = [
            (socket.AF_INET, socket.SOCK_STREAM, 6, '', ('93.184.216.34', 0))
        ]

        normalized = validate_and_normalize_url('https://example.com:443')

        self.assertEqual(normalized, 'https://example.com')

    @patch('url_validation.socket.getaddrinfo')
    def test_removes_fragment_from_normalized_url(self, mock_getaddrinfo):
        mock_getaddrinfo.return_value = [
            (socket.AF_INET, socket.SOCK_STREAM, 6, '', ('93.184.216.34', 0))
        ]

        normalized = validate_and_normalize_url('https://example.com/path?x=1#section')

        self.assertEqual(normalized, 'https://example.com/path?x=1')

    def test_requires_url_value(self):
        with self.assertRaises(InvalidURLException) as ctx:
            validate_and_normalize_url('  ')

        self.assertIn('URL is required', str(ctx.exception))

    @patch('url_validation.socket.getaddrinfo', side_effect=socket.gaierror)
    def test_rejects_unresolvable_hostname(self, mock_getaddrinfo):
        with self.assertRaises(InvalidURLException) as ctx:
            validate_and_normalize_url('http://unknown.test')

        self.assertIn('Unable to resolve hostname', str(ctx.exception))


if __name__ == '__main__':
    unittest.main()
