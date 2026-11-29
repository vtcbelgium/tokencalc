"""
OTHRYS Fleet Sentinel - Live vital checks for critical services.
Monitors health endpoints and privacy compliance for deployed services.
"""

import unittest
from unittest.mock import patch, MagicMock
import urllib.request
import urllib.error
import json
import time
from datetime import datetime, timezone


# Configuration for monitored services
SERVICES = {
    "TokenCalc": {
        "name": "TokenCalc",
        "url": "https://tokencalc.othrys.be/",
        "vitals": {
            "privacy": {
                "endpoint": "https://othrys.be/legal/privacy",
                "expected_status": 200,
                "description": "Privacy & Legal compliance endpoint"
            }
        }
    }
}


def check_vital(service_name: str, vital_name: str) -> dict:
    """
    Check a specific vital for a service.
    
    Args:
        service_name: Name of the service to check
        vital_name: Name of the vital to check
        
    Returns:
        dict with keys: success, status_code, error, timestamp
    """
    if service_name not in SERVICES:
        return {
            "success": False,
            "status_code": None,
            "error": f"Unknown service: {service_name}",
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
    
    service = SERVICES[service_name]
    if vital_name not in service["vitals"]:
        return {
            "success": False,
            "status_code": None,
            "error": f"Unknown vital: {vital_name}",
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
    
    vital = service["vitals"][vital_name]
    url = vital["endpoint"]
    expected_status = vital.get("expected_status", 200)
    
    result = {
        "success": False,
        "status_code": None,
        "error": None,
        "timestamp": datetime.now(timezone.utc).isoformat()
    }
    
    try:
        request = urllib.request.Request(url, method='GET')
        request.add_header('User-Agent', 'OTHRYS-Fleet-Sentinel/1.0')
        
        with urllib.request.urlopen(request, timeout=10) as response:
            status_code = response.status
            result["status_code"] = status_code
            
            if status_code == expected_status:
                result["success"] = True
            else:
                result["error"] = f"Unexpected status code: {status_code} (expected {expected_status})"
                
    except urllib.error.HTTPError as e:
        result["status_code"] = e.code
        result["error"] = f"HTTP Error {e.code}: {e.reason}"
    except urllib.error.URLError as e:
        result["error"] = f"URL Error: {e.reason}"
    except Exception as e:
        result["error"] = f"Unexpected error: {str(e)}"
    
    return result


def check_service_vitals(service_name: str) -> dict:
    """
    Check all vitals for a service.
    
    Args:
        service_name: Name of the service to check
        
    Returns:
        dict with service name, vitals results, and overall status
    """
    if service_name not in SERVICES:
        return {
            "service": service_name,
            "vitals": {},
            "overall_success": False,
            "error": f"Unknown service: {service_name}",
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
    
    service = SERVICES[service_name]
    vitals_results = {}
    all_success = True
    
    for vital_name in service["vitals"]:
        result = check_vital(service_name, vital_name)
        vitals_results[vital_name] = result
        if not result["success"]:
            all_success = False
    
    return {
        "service": service_name,
        "vitals": vitals_results,
        "overall_success": all_success,
        "timestamp": datetime.now(timezone.utc).isoformat()
    }


def run_all_checks() -> dict:
    """
    Run vital checks for all configured services.
    
    Returns:
        dict with all check results
    """
    results = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "services": {},
        "overall_success": True
    }
    
    for service_name in SERVICES:
        service_result = check_service_vitals(service_name)
        results["services"][service_name] = service_result
        if not service_result["overall_success"]:
            results["overall_success"] = False
    
    return results


class TestFleetSentinel(unittest.TestCase):
    """Test suite for Fleet Sentinel vital checks."""
    
    @patch('urllib.request.urlopen')
    def test_check_vital_success(self, mock_urlopen):
        """Test successful vital check."""
        mock_response = MagicMock()
        mock_response.status = 200
        mock_response.__enter__ = MagicMock(return_value=mock_response)
        mock_response.__exit__ = MagicMock(return_value=False)
        mock_urlopen.return_value = mock_response
        
        result = check_vital("TokenCalc", "privacy")
        
        self.assertTrue(result["success"])
        self.assertEqual(result["status_code"], 200)
        self.assertIsNone(result["error"])
    
    @patch('urllib.request.urlopen')
    def test_check_vital_http_error_402(self, mock_urlopen):
        """Test vital check with HTTP 402 Payment Required error."""
        mock_urlopen.side_effect = urllib.error.HTTPError(
            url="https://othrys.be/legal/privacy",
            code=402,
            msg="Payment Required",
            hdrs={},
            fp=None
        )
        
        result = check_vital("TokenCalc", "privacy")
        
        self.assertFalse(result["success"])
        self.assertEqual(result["status_code"], 402)
        self.assertIn("402", result["error"])
    
    @patch('urllib.request.urlopen')
    def test_check_vital_http_error_404(self, mock_urlopen):
        """Test vital check with HTTP 404 Not Found error."""
        mock_urlopen.side_effect = urllib.error.HTTPError(
            url="https://othrys.be/legal/privacy",
            code=404,
            msg="Not Found",
            hdrs={},
            fp=None
        )
        
        result = check_vital("TokenCalc", "privacy")
        
        self.assertFalse(result["success"])
        self.assertEqual(result["status_code"], 404)
    
    @patch('urllib.request.urlopen')
    def test_check_vital_url_error(self, mock_urlopen):
        """Test vital check with URL error (network issue)."""
        mock_urlopen.side_effect = urllib.error.URLError("Connection refused")
        
        result = check_vital("TokenCalc", "privacy")
        
        self.assertFalse(result["success"])
        self.assertIsNone(result["status_code"])
        self.assertIn("Connection refused", result["error"])
    
    def test_check_vital_unknown_service(self):
        """Test vital check for unknown service."""
        result = check_vital("UnknownService", "privacy")
        
        self.assertFalse(result["success"])
        self.assertIn("Unknown service", result["error"])
    
    def test_check_vital_unknown_vital(self):
        """Test vital check for unknown vital."""
        result = check_vital("TokenCalc", "unknown_vital")
        
        self.assertFalse(result["success"])
        self.assertIn("Unknown vital", result["error"])
    
    @patch('urllib.request.urlopen')
    def test_check_service_vitals_all_pass(self, mock_urlopen):
        """Test checking all vitals for a service when all pass."""
        mock_response = MagicMock()
        mock_response.status = 200
        mock_response.__enter__ = MagicMock(return_value=mock_response)
        mock_response.__exit__ = MagicMock(return_value=False)
        mock_urlopen.return_value = mock_response
        
        result = check_service_vitals("TokenCalc")
        
        self.assertTrue(result["overall_success"])
        self.assertIn("privacy", result["vitals"])
        self.assertTrue(result["vitals"]["privacy"]["success"])
    
    @patch('urllib.request.urlopen')
    def test_check_service_vitals_one_fails(self, mock_urlopen):
        """Test checking all vitals for a service when one fails."""
        call_count = [0]
        
        def side_effect(*args, **kwargs):
            call_count[0] += 1
            if call_count[0] == 1:
                # First call (privacy) fails
                raise urllib.error.HTTPError(
                    url="https://othrys.be/legal/privacy",
                    code=402,
                    msg="Payment Required",
                    hdrs={},
                    fp=None
                )
            else:
                # Second call succeeds
                mock_response = MagicMock()
                mock_response.status = 200
                mock_response.__enter__ = MagicMock(return_value=mock_response)
                mock_response.__exit__ = MagicMock(return_value=False)
                return mock_response
        
        mock_urlopen.side_effect = side_effect
        
        result = check_service_vitals("TokenCalc")
        
        self.assertFalse(result["overall_success"])
        self.assertIn("privacy", result["vitals"])
        self.assertFalse(result["vitals"]["privacy"]["success"])
    
    def test_check_service_vitals_unknown_service(self):
        """Test checking vitals for unknown service."""
        result = check_service_vitals("UnknownService")
        
        self.assertFalse(result["overall_success"])
        self.assertIn("Unknown service", result["error"])
    
    @patch('urllib.request.urlopen')
    def test_run_all_checks_all_pass(self, mock_urlopen):
        """Test running all checks when all pass."""
        mock_response = MagicMock()
        mock_response.status = 200
        mock_response.__enter__ = MagicMock(return_value=mock_response)
        mock_response.__exit__ = MagicMock(return_value=False)
        mock_urlopen.return_value = mock_response
        
        result = run_all_checks()
        
        self.assertTrue(result["overall_success"])
        self.assertIn("TokenCalc", result["services"])
    
    @patch('urllib.request.urlopen')
    def test_run_all_checks_one_fails(self, mock_urlopen):
        """Test running all checks when one fails."""
        mock_urlopen.side_effect = urllib.error.HTTPError(
            url="https://othrys.be/legal/privacy",
            code=402,
            msg="Payment Required",
            hdrs={},
            fp=None
        )
        
        result = run_all_checks()
        
        self.assertFalse(result["overall_success"])
        self.assertIn("TokenCalc", result["services"])
        self.assertFalse(result["services"]["TokenCalc"]["overall_success"])


if __name__ == '__main__':
    unittest.main()
