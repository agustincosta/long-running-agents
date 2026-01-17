"""Integration tests for Celery tasks."""

from unittest.mock import MagicMock, patch


class TestWeatherTask:
    """Tests for weather task."""

    def test_weather_task_execution(self):
        """Test weather task returns expected format."""
        from worker.tasks.weather_task import weather_task

        with patch("worker.tasks.weather_task.time.sleep"):
            with patch("worker.tasks.base.BaseToolTask._send_callback"):
                result = weather_task.run(
                    tool_call_id="tc-123",
                    location="London",
                    units="celsius",
                )

                assert "location" in result
                assert result["location"] == "London"
                assert "temperature" in result
                assert "condition" in result
                assert "humidity" in result
                assert "wind_speed" in result
                assert result["units"] == "celsius"

    def test_weather_task_fahrenheit(self):
        """Test weather task with fahrenheit units."""
        from worker.tasks.weather_task import weather_task

        with patch("worker.tasks.weather_task.time.sleep"):
            with patch("worker.tasks.base.BaseToolTask._send_callback"):
                result = weather_task.run(
                    tool_call_id="tc-123",
                    location="New York",
                    units="fahrenheit",
                )

                assert result["units"] == "fahrenheit"
                assert "°F" in result["temperature"]


class TestTranslateTask:
    """Tests for translate task."""

    def test_translate_task_execution(self):
        """Test translate task returns expected format."""
        from worker.tasks.translate_task import translate_task

        with patch("worker.tasks.translate_task.time.sleep"):
            with patch("worker.tasks.base.BaseToolTask._send_callback"):
                result = translate_task.run(
                    tool_call_id="tc-456",
                    text="hello",
                    target_language="spanish",
                )

                assert "original_text" in result
                assert result["original_text"] == "hello"
                assert "translated_text" in result
                assert result["translated_text"] == "hola"
                assert result["target_language"] == "spanish"
                assert "confidence" in result

    def test_translate_task_unknown_phrase(self):
        """Test translate task with unknown phrase."""
        from worker.tasks.translate_task import translate_task

        with patch("worker.tasks.translate_task.time.sleep"):
            with patch("worker.tasks.base.BaseToolTask._send_callback"):
                result = translate_task.run(
                    tool_call_id="tc-789",
                    text="some unknown phrase",
                    target_language="french",
                )

                assert result["translated_text"].startswith("[french]")


class TestBaseToolTask:
    """Tests for BaseToolTask."""

    def test_callback_on_success(self):
        """Test that callback is sent on task success."""
        from worker.tasks.base import BaseToolTask

        task = BaseToolTask()

        with patch.object(task, "_send_callback") as mock_callback:
            task.on_success(
                retval={"result": "data"},
                task_id="celery-123",
                args=(),
                kwargs={"tool_call_id": "tc-123"},
            )

            mock_callback.assert_called_once_with(
                tool_call_id="tc-123",
                status="completed",
                result={"result": "data"},
            )

    def test_callback_on_failure(self):
        """Test that callback is sent on task failure."""
        from worker.tasks.base import BaseToolTask

        task = BaseToolTask()

        with patch.object(task, "_send_callback") as mock_callback:
            task.on_failure(
                exc=Exception("Test error"),
                task_id="celery-123",
                args=(),
                kwargs={"tool_call_id": "tc-456"},
                einfo=None,
            )

            mock_callback.assert_called_once_with(
                tool_call_id="tc-456",
                status="failed",
                error="Test error",
            )

    def test_send_callback_http_request(self):
        """Test that callback sends HTTP request."""
        from worker.tasks.base import BaseToolTask

        task = BaseToolTask()

        with patch("worker.tasks.base.httpx.Client") as mock_client:
            mock_response = MagicMock()
            mock_response.raise_for_status = MagicMock()
            mock_client_instance = MagicMock()
            mock_client_instance.post.return_value = mock_response
            mock_client_instance.__enter__ = MagicMock(
                return_value=mock_client_instance
            )
            mock_client_instance.__exit__ = MagicMock(return_value=None)
            mock_client.return_value = mock_client_instance

            task._send_callback(
                tool_call_id="tc-123",
                status="completed",
                result={"data": "test"},
            )

            mock_client_instance.post.assert_called_once()
            call_args = mock_client_instance.post.call_args
            assert "callback" in call_args[0][0]
            assert call_args[1]["json"]["tool_call_id"] == "tc-123"
            assert call_args[1]["json"]["status"] == "completed"
