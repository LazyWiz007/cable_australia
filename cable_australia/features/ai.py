"""The one place that calls an AI service. Off without a key, as in the demo."""

import json

import frappe
from frappe import _

MODEL = "claude-opus-5-6"


def uses_ai():
	return bool(frappe.conf.get("anthropic_api_key"))


def or_nothing(kind):
	return {"anyOf": [kind, {"type": "null"}]}


def record(**fields):
	return {"type": "object", "properties": fields, "required": list(fields), "additionalProperties": False}


def ask(task, content, shape, failed, sorry):
	"""Returns the answer in the given shape. When anything goes wrong, staff see `failed` and the reason in the Error Log, and the person sees `sorry`."""
	import anthropic

	def give_up(reason):
		frappe.log_error(title=failed, message=reason)
		frappe.db.commit()  # the message below would undo the log
		frappe.throw(sorry)

	try:
		client = anthropic.Anthropic(api_key=frappe.conf.anthropic_api_key, timeout=90, max_retries=1)
		reply = client.beta.messages.create(
			model=MODEL,
			max_tokens=16000,
			system=task,
			messages=[{"role": "user", "content": content}],
			output_config={"effort": "medium", "format": {"type": "json_schema", "schema": shape}},
			betas=["server-side-fallback-2026-07-01"],
			fallbacks="default",
		)
	except anthropic.AuthenticationError:
		give_up("The AI key was refused. Save a working key.")
	except anthropic.RateLimitError:
		give_up("The AI service says too many requests, or the spending limit is reached.")
	except anthropic.APIStatusError as error:
		give_up(f"The AI service answered {error.status_code}: {error.message}")
	except anthropic.APIConnectionError as error:
		give_up(f"The AI service could not be reached: {type(error).__name__}")

	if reply.stop_reason != "end_turn":
		give_up(f"The AI stopped early: {reply.stop_reason}")
	try:
		answer = json.loads(next(part.text for part in reversed(reply.content) if part.type == "text"))
		return {key: answer[key] for key in shape["required"]}
	except (StopIteration, ValueError, KeyError, TypeError):
		give_up("The AI answer could not be read.")
