from rest_framework.renderers import JSONRenderer, BaseRenderer


class CommonRenderer(JSONRenderer):
    charset = "utf-8"

    def render(self, data, accepted_media_type=None, renderer_context=None):
        response = renderer_context.get("response") if renderer_context else None
        status_code = getattr(response, "status_code", 200)
        is_exception = (
            bool(getattr(response, "exception", False)) if response else False
        )

        if is_exception or self._is_envelope(data):
            return super().render(data, accepted_media_type, renderer_context)

        envelope = {"success": status_code < 400}

        if status_code >= 400:
            if isinstance(data, dict) and "message" in data:
                envelope["message"] = data["message"]
                if "details" in data:
                    envelope["details"] = data["details"]
            else:
                envelope["errors"] = data or {}
        else:
            envelope.update(self._extract_success_payload(data))

        meta = self._build_meta(renderer_context)
        if meta:
            envelope["meta"] = meta

        return super().render(envelope, accepted_media_type, renderer_context)

    @staticmethod
    def _is_envelope(data) -> bool:
        return isinstance(data, dict) and "success" in data and "meta" in data

    @staticmethod
    def _extract_success_payload(data) -> dict:
        payload = {}

        if data is None:
            return {"data": None}

        if isinstance(data, dict) and ("message" in data or "data" in data):
            if data.get("message"):
                payload["message"] = data["message"]
            if "data" in data:
                payload["data"] = data["data"]
            for key, value in data.items():
                if key not in ("message", "data"):
                    payload[key] = value
        else:
            payload["data"] = data

        return payload

    @staticmethod
    def _build_meta(renderer_context) -> dict | None:
        request = renderer_context.get("request") if renderer_context else None
        if request is None:
            return None
        try:
            from django_guid.context import guid

            request_id = guid.get()
            if request_id:
                return {"request_id": request_id}
        except Exception:
            pass
        return None


class JPEGRenderer(BaseRenderer):
    media_type = "image/jpeg"
    format = "jpg"
    charset = None
    render_style = "binary"

    def render(self, data, accepted_media_type=None, renderer_context=None):
        return data
