# Vision Failure Check - Moonraker Component
# This replaces the Klipper plugin approach to avoid MCU communication issues

import logging
import asyncio
import os
import base64
import requests
from typing import Dict, Any, Optional

class VisionFailureCheck:
    def __init__(self, config):
        self.server = config.get_server()
        self.name = config.get_name()

        # Configuration
        self.groq_api_key = config.get('groq_api_key')
        self.telegram_bot_token = config.get('telegram_bot_token', None)
        self.telegram_chat_id = config.get('telegram_chat_id', None)
        self.camera_url = config.get('camera_url', 'http://localhost/webcam/?action=snapshot')
        self.enabled = config.getboolean('enabled', True)
        self.sensitivity = config.get('sensitivity', 'medium')
        self.check_interval = config.getint('check_interval', 600)  # Default: 10 minutes
        self.pause_on_failure = config.getboolean('pause_on_failure', True)

        # Validate required settings
        if not self.groq_api_key:
            raise config.error("groq_api_key is required")

        self.logger = logging.getLogger(f"moonraker.{self.name}")
        self.logger.info("Vision Failure Check component initialized")

        # Register remote methods for G-code macro calls
        self.server.register_remote_method("vision_check_frame", self.check_frame)
        self.server.register_remote_method("vision_test_telegram", self.test_telegram)
        self.server.register_remote_method("vision_simulate_failure", self.simulate_failure)
        self.server.register_remote_method("vision_get_config", self.get_config)
        self.server.register_remote_method("vision_test_analysis", self.test_analysis)

    async def check_frame(self) -> Dict[str, Any]:
        """Main vision check method called from G-code macros"""
        try:
            if not self.enabled:
                self.logger.info("Vision check disabled, skipping")
                return {"success": True, "failure_detected": False, "message": "disabled"}

            self.logger.info("Starting vision check...")

            # Capture image
            image_data = await self._capture_image()
            if not image_data:
                return {"success": False, "message": "Failed to capture image"}

            # Analyze with Groq
            analysis_result = await self._analyze_image(image_data)
            if not analysis_result["success"]:
                return analysis_result

            failure_detected = analysis_result["failure_detected"]
            confidence = analysis_result.get("confidence", "unknown")
            description = analysis_result.get("description", "")

            self.logger.info(f"Vision analysis complete - Failure: {failure_detected}, Confidence: {confidence}")

            # Send notification if failure detected
            if failure_detected and self.telegram_bot_token:
                await self._send_telegram_notification(image_data, description, confidence)

            return {
                "success": True,
                "failure_detected": failure_detected,
                "confidence": confidence,
                "description": description,
                "message": f"Check complete - {'Failure detected' if failure_detected else 'Print looks good'}"
            }

        except Exception as e:
            self.logger.error(f"Vision check failed: {e}")
            return {"success": False, "message": f"Error: {str(e)}"}

    async def test_telegram(self) -> Dict[str, Any]:
        """Test Telegram notifications"""
        try:
            if not self.telegram_bot_token:
                return {"success": False, "message": "Telegram not configured"}

            # Capture image for test
            image_data = await self._capture_image()
            if not image_data:
                return {"success": False, "message": "Failed to capture test image"}

            await self._send_telegram_notification(
                image_data,
                "Test notification from Klipper AI Vision",
                "test"
            )

            return {"success": True, "message": "Test notification sent"}

        except Exception as e:
            self.logger.error(f"Telegram test failed: {e}")
            return {"success": False, "message": f"Error: {str(e)}"}

    async def simulate_failure(self) -> Dict[str, Any]:
        """Simulate a failure detection for testing"""
        try:
            self.logger.info("Simulating failure detection...")

            # Capture image
            image_data = await self._capture_image()
            if not image_data:
                return {"success": False, "message": "Failed to capture image"}

            # Send notification with simulated failure
            if self.telegram_bot_token:
                await self._send_telegram_notification(
                    image_data,
                    "SIMULATED FAILURE: This is a test of the failure detection system",
                    "simulated"
                )

            return {
                "success": True,
                "failure_detected": True,
                "confidence": "simulated",
                "description": "Simulated failure for testing",
                "message": "Simulated failure detection complete"
            }

        except Exception as e:
            self.logger.error(f"Failure simulation failed: {e}")
            return {"success": False, "message": f"Error: {str(e)}"}

    async def get_config(self) -> Dict[str, Any]:
        """Get current configuration values"""
        return {
            "enabled": self.enabled,
            "check_interval": self.check_interval,
            "pause_on_failure": self.pause_on_failure,
            "sensitivity": self.sensitivity,
            "telegram_enabled": bool(self.telegram_bot_token and self.telegram_chat_id),
            "camera_url": self.camera_url
        }

    async def test_analysis(self) -> Dict[str, Any]:
        """Test the AI analysis with current image - for debugging"""
        try:
            self.logger.info("Testing AI analysis...")

            # Capture image
            image_data = await self._capture_image()
            if not image_data:
                return {"success": False, "message": "Failed to capture image"}

            # Analyze with Groq
            analysis_result = await self._analyze_image(image_data)
            if not analysis_result["success"]:
                return analysis_result

            # Return detailed analysis for debugging
            return {
                "success": True,
                "analysis_result": analysis_result,
                "sensitivity": self.sensitivity,
                "message": f"Analysis complete: {analysis_result['description']}"
            }

        except Exception as e:
            self.logger.error(f"Analysis test failed: {e}")
            return {"success": False, "message": f"Error: {str(e)}"}

    async def _capture_image(self) -> Optional[bytes]:
        """Capture image from camera"""
        try:
            self.logger.debug(f"Capturing image from: {self.camera_url}")

            # Run in thread pool to avoid blocking
            loop = asyncio.get_event_loop()
            response = await loop.run_in_executor(
                None,
                lambda: requests.get(self.camera_url, timeout=10)
            )

            if response.status_code == 200:
                self.logger.debug(f"Image captured successfully, size: {len(response.content)} bytes")
                return response.content
            else:
                self.logger.error(f"Failed to capture image: HTTP {response.status_code}")
                return None

        except Exception as e:
            self.logger.error(f"Image capture error: {e}")
            return None

    async def _analyze_image(self, image_data: bytes) -> Dict[str, Any]:
        """Analyze image using Groq API"""
        try:
            # Encode image
            image_base64 = base64.b64encode(image_data).decode('utf-8')

            # Prepare API request
            headers = {
                'Authorization': f'Bearer {self.groq_api_key}',
                'Content-Type': 'application/json'
            }

            # Build prompt based on sensitivity - optimized for minimal tokens
            prompts = {
                'low': """3D print failure detector. Analyze image.

ONLY report FAILURE for:
- Spaghetti (filament in air)
- Print detached from bed
- Major shifts
- No filament extruding
- Print knocked over

Respond: 'FAILURE' or 'SUCCESS' + brief reason.""",

                'medium': """3D print failure detector. Analyze image.

Report FAILURE for:
- Spaghetti printing
- Print detachment
- Layer shifts
- Air printing (no filament)
- Print collisions
- Severe warping

Respond: 'FAILURE' or 'SUCCESS' + brief explanation.""",

                'high': """3D print failure detector.

Report FAILURE for any issues:
- Spaghetti, detachment, shifts, air printing, warping, collisions, deformation

Respond: 'FAILURE' or 'SUCCESS' + short reason."""
            }

            prompt = prompts.get(self.sensitivity, prompts['medium'])

            payload = {
                'model': 'llama-3.2-90b-vision-preview',
                'messages': [
                    {
                        'role': 'user',
                        'content': [
                            {'type': 'text', 'text': prompt},
                            {
                                'type': 'image_url',
                                'image_url': {
                                    'url': f'data:image/jpeg;base64,{image_base64}'
                                }
                            }
                        ]
                    }
                ],
                'max_tokens': 50,
                'temperature': 0.0
            }

            # Make API call in thread pool
            loop = asyncio.get_event_loop()
            response = await loop.run_in_executor(
                None,
                lambda: requests.post(
                    'https://api.groq.com/openai/v1/chat/completions',
                    headers=headers,
                    json=payload,
                    timeout=30
                )
            )

            if response.status_code != 200:
                self.logger.error(f"Groq API error: {response.status_code} - {response.text}")
                return {"success": False, "message": f"API error: {response.status_code}"}

            result = response.json()
            content = result['choices'][0]['message']['content']

            # Improved parsing logic
            content_upper = content.upper()

            # Look for failure indicators
            failure_keywords = ['FAILURE', 'SPAGHETTI', 'DETACHED', 'LAYER SHIFT', 'AIR PRINTING',
                              'NO FILAMENT', 'BLOB', 'KNOCKED OVER', 'WARPING', 'LIFTING']

            success_keywords = ['SUCCESS', 'NORMAL', 'GOOD', 'PROPER', 'PROCEEDING']

            # Check for explicit failure/success
            failure_detected = False
            if content_upper.startswith('FAILURE'):
                failure_detected = True
            elif content_upper.startswith('SUCCESS'):
                failure_detected = False
            else:
                # If no explicit FAILURE/SUCCESS, look for keywords
                failure_score = sum(1 for keyword in failure_keywords if keyword in content_upper)
                success_score = sum(1 for keyword in success_keywords if keyword in content_upper)

                if failure_score > success_score:
                    failure_detected = True
                    self.logger.warning(f"Detected failure based on keywords: {failure_score} failure vs {success_score} success indicators")

            # Determine confidence level
            if failure_detected:
                if 'SPAGHETTI' in content_upper or 'AIR PRINTING' in content_upper or 'NO FILAMENT' in content_upper:
                    confidence = "very_high"
                elif content_upper.startswith('FAILURE'):
                    confidence = "high"
                else:
                    confidence = "medium"
            else:
                confidence = "good"

            self.logger.info(f"Groq analysis result: {failure_detected}")
            self.logger.debug(f"Full Groq response: {content}")

            return {
                "success": True,
                "failure_detected": failure_detected,
                "confidence": confidence,
                "description": content
            }

        except Exception as e:
            self.logger.error(f"Image analysis error: {e}")
            return {"success": False, "message": f"Analysis error: {str(e)}"}

    async def _send_telegram_notification(self, image_data: bytes, description: str, confidence: str):
        """Send Telegram notification with image"""
        try:
            if not self.telegram_bot_token or not self.telegram_chat_id:
                self.logger.warning("Telegram not fully configured")
                return

            # Prepare message
            status = "🚨 PRINT FAILURE DETECTED" if "FAILURE" in description.upper() else "📸 Vision Check"
            message = f"{status}\n\nConfidence: {confidence}\n\nDetails: {description}"

            # Send photo with caption in thread pool
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(
                None,
                self._send_telegram_photo,
                image_data,
                message
            )

            self.logger.info("Telegram notification sent successfully")

        except Exception as e:
            self.logger.error(f"Telegram notification error: {e}")

    def _send_telegram_photo(self, image_data: bytes, caption: str):
        """Send photo to Telegram (blocking, run in thread pool)"""
        url = f"https://api.telegram.org/bot{self.telegram_bot_token}/sendPhoto"

        files = {'photo': ('image.jpg', image_data, 'image/jpeg')}
        data = {
            'chat_id': self.telegram_chat_id,
            'caption': caption
        }

        response = requests.post(url, files=files, data=data, timeout=30)
        response.raise_for_status()

def load_component(config):
    return VisionFailureCheck(config)