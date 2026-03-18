import copy
import json
import pytest
import pydantic
from pydantic import BaseModel
from typing import List, Optional
from llm_vertex_gemini import cleanup_schema, is_youtube_url
import llm


@pytest.mark.parametrize(
    "schema,expected",
    [
        # Test 1: Top-level keys removal
        (
            {
                "$schema": "http://json-schema.org/draft-07/schema#",
                "title": "Example Schema",
                "additionalProperties": False,
                "type": "object",
            },
            {"type": "object"},
        ),
        # Test 2: Preserve keys within a "properties" block
        (
            {
                "type": "object",
                "properties": {
                    "authors": {"type": "string"},
                    "title": {"type": "string"},
                    "reference": {"type": "string"},
                    "year": {"type": "string"},
                },
                "title": "This should be removed from the top-level",
            },
            {
                "type": "object",
                "properties": {
                    "authors": {"type": "string"},
                    "title": {"type": "string"},
                    "reference": {"type": "string"},
                    "year": {"type": "string"},
                },
            },
        ),
        # Test 3: Nested keys outside and inside properties block
        (
            {
                "definitions": {
                    "info": {
                        "title": "Info title",
                        "description": "A description",
                        "properties": {
                            "name": {
                                "title": "Name Title",
                                "type": "string",
                            },
                            "$schema": {"type": "string"},
                        },
                    }
                },
                "$schema": "http://example.com/schema",
            },
            {
                "definitions": {
                    "info": {
                        "description": "A description",
                        "properties": {
                            "name": {"title": "Name Title", "type": "string"},
                            "$schema": {"type": "string"},
                        },
                    }
                }
            },
        ),
        # Test 4: List of schemas
        (
            [
                {
                    "$schema": "http://json-schema.org/draft-07/schema#",
                    "type": "object",
                },
                {"title": "Should be removed", "type": "array"},
            ],
            [{"type": "object"}, {"type": "array"}],
        ),
    ],
)
def test_cleanup_schema(schema, expected):
    result = cleanup_schema(schema)
    assert result == expected


@pytest.mark.parametrize(
    "schema,expected",
    [
        # Test 1: Direct model reference (Person with Address)
        (
            {
                "properties": {
                    "name": {"type": "string"},
                    "address": {"$ref": "#/$defs/Address"},
                },
                "required": ["name", "address"],
                "type": "object",
                "$defs": {
                    "Address": {
                        "properties": {
                            "street": {"type": "string"},
                            "city": {"type": "string"},
                        },
                        "required": ["street", "city"],
                        "type": "object",
                    }
                },
            },
            {
                "properties": {
                    "name": {"type": "string"},
                    "address": {
                        "properties": {
                            "street": {"type": "string"},
                            "city": {"type": "string"},
                        },
                        "required": ["street", "city"],
                        "type": "object",
                    },
                },
                "required": ["name", "address"],
                "type": "object",
            },
        ),
        # Test 2: List of models (Dogs with List[Dog])
        (
            {
                "properties": {
                    "dogs": {"items": {"$ref": "#/$defs/Dog"}, "type": "array"}
                },
                "required": ["dogs"],
                "type": "object",
                "$defs": {
                    "Dog": {
                        "properties": {
                            "name": {"type": "string"},
                            "age": {"type": "integer"},
                        },
                        "required": ["name", "age"],
                        "type": "object",
                    }
                },
            },
            {
                "properties": {
                    "dogs": {
                        "items": {
                            "properties": {
                                "name": {"type": "string"},
                                "age": {"type": "integer"},
                            },
                            "required": ["name", "age"],
                            "type": "object",
                        },
                        "type": "array",
                    }
                },
                "required": ["dogs"],
                "type": "object",
            },
        ),
        # Test 3: Optional model field
        (
            {
                "properties": {
                    "name": {"type": "string"},
                    "employer": {
                        "anyOf": [{"$ref": "#/$defs/Company"}, {"type": "null"}]
                    },
                },
                "required": ["name"],
                "type": "object",
                "$defs": {
                    "Company": {
                        "properties": {"company_name": {"type": "string"}},
                        "required": ["company_name"],
                        "type": "object",
                    }
                },
            },
            {
                "properties": {
                    "name": {"type": "string"},
                    "employer": {
                        "anyOf": [
                            {
                                "properties": {"company_name": {"type": "string"}},
                                "required": ["company_name"],
                                "type": "object",
                            },
                            {"type": "null"},
                        ]
                    },
                },
                "required": ["name"],
                "type": "object",
            },
        ),
        # Test 4: Nested composition (Customer -> List[Order] -> List[Item])
        (
            {
                "properties": {
                    "name": {"type": "string"},
                    "orders": {"items": {"$ref": "#/$defs/Order"}, "type": "array"},
                },
                "required": ["name", "orders"],
                "type": "object",
                "$defs": {
                    "Order": {
                        "properties": {
                            "items": {
                                "items": {"$ref": "#/$defs/Item"},
                                "type": "array",
                            }
                        },
                        "required": ["items"],
                        "type": "object",
                    },
                    "Item": {
                        "properties": {
                            "product_name": {"type": "string"},
                            "quantity": {"type": "integer"},
                        },
                        "required": ["product_name", "quantity"],
                        "type": "object",
                    },
                },
            },
            {
                "properties": {
                    "name": {"type": "string"},
                    "orders": {
                        "items": {
                            "properties": {
                                "items": {
                                    "items": {
                                        "properties": {
                                            "product_name": {"type": "string"},
                                            "quantity": {"type": "integer"},
                                        },
                                        "required": ["product_name", "quantity"],
                                        "type": "object",
                                    },
                                    "type": "array",
                                }
                            },
                            "required": ["items"],
                            "type": "object",
                        },
                        "type": "array",
                    },
                },
                "required": ["name", "orders"],
                "type": "object",
            },
        ),
    ],
)
def test_cleanup_schema_with_refs(schema, expected):
    """Test that $ref resolution works for various nested model patterns."""
    result = cleanup_schema(copy.deepcopy(schema))
    assert result == expected


def test_recursive_schema_raises_error():
    recursive_schema = {
        "properties": {
            "value": {"type": "string"},
            "next": {"anyOf": [{"$ref": "#/$defs/Node"}, {"type": "null"}]},
        },
        "required": ["value"],
        "type": "object",
        "$defs": {
            "Node": {
                "properties": {
                    "value": {"type": "string"},
                    "next": {"anyOf": [{"$ref": "#/$defs/Node"}, {"type": "null"}]},
                },
                "required": ["value"],
                "type": "object",
            }
        },
    }

    with pytest.raises(ValueError) as exc_info:
        cleanup_schema(copy.deepcopy(recursive_schema))

    error_message = str(exc_info.value)
    assert "Recursive schema detected" in error_message
    assert "Node" in error_message
    assert "directly references itself" in error_message


def test_indirect_recursive_schema_raises_error():
    indirect_recursive_schema = {
        "properties": {"name": {"type": "string"}, "b_field": {"$ref": "#/$defs/B"}},
        "required": ["name"],
        "type": "object",
        "$defs": {
            "A": {
                "properties": {
                    "name": {"type": "string"},
                    "b_field": {"$ref": "#/$defs/B"},
                },
                "required": ["name"],
                "type": "object",
            },
            "B": {
                "properties": {
                    "id": {"type": "integer"},
                    "a_field": {"$ref": "#/$defs/A"},
                },
                "required": ["id"],
                "type": "object",
            },
        },
    }

    with pytest.raises(ValueError) as exc_info:
        cleanup_schema(copy.deepcopy(indirect_recursive_schema))

    error_message = str(exc_info.value)
    assert "Recursive schema detected" in error_message
    assert "indirectly references itself through" in error_message
    assert "A" in error_message and "B" in error_message


def test_recursive_pydantic_model_raises_error():
    class Node(BaseModel):
        value: str
        next: Optional["Node"] = None

    pydantic_schema = Node.model_json_schema()

    with pytest.raises(ValueError) as exc_info:
        cleanup_schema(copy.deepcopy(pydantic_schema))

    error_message = str(exc_info.value)
    assert "Recursive schema detected" in error_message
    assert "directly references itself" in error_message


def test_indirect_recursive_pydantic_models_raise_error():
    class B(BaseModel):
        id: int
        a_field: "A"

    class A(BaseModel):
        name: str
        b_field: B

    pydantic_schema = A.model_json_schema()

    with pytest.raises(ValueError) as exc_info:
        cleanup_schema(copy.deepcopy(pydantic_schema))

    error_message = str(exc_info.value)
    assert "Recursive schema detected" in error_message
    assert "indirectly references itself through" in error_message
    assert "A" in error_message and "B" in error_message


def test_youtube_url_detection():
    assert is_youtube_url("https://www.youtube.com/watch?v=abc123")
    assert is_youtube_url("https://youtu.be/abc123")
    assert is_youtube_url("https://www.youtube.com/embed/abc123")
    assert is_youtube_url("http://www.youtube.com/watch?v=abc123")
    assert is_youtube_url("http://youtu.be/abc123")
    assert is_youtube_url("https://www.youtube.com/watch?v=abc123&feature=share")
    assert not is_youtube_url("https://example.com/video.mp4")
    assert not is_youtube_url("https://vimeo.com/123456")
    assert not is_youtube_url("https://www.youtube.com/user/username")
    assert not is_youtube_url("https://www.youtube.com/")
    assert not is_youtube_url(None)


def test_vertex_model_ids_have_vertex_prefix():
    """All registered models should have vertex/ prefix."""
    model = llm.get_model("vertex/gemini-2.0-flash")
    assert model.model_id == "vertex/gemini-2.0-flash"


def test_thinking_level_in_request_body():
    """Thinking level should be included in the request body when set."""
    model = llm.get_model("vertex/gemini-3-flash-preview")

    class MockPrompt:
        prompt = "test"
        system = None
        attachments = []
        tools = None
        schema = None
        tool_results = None

    mock_prompt = MockPrompt()
    mock_prompt.options = model.Options(thinking_level="high")

    body = model.build_request_body(mock_prompt, None)

    assert "generationConfig" in body
    assert "thinkingConfig" in body["generationConfig"]
    assert body["generationConfig"]["thinkingConfig"]["thinkingLevel"] == "high"


def test_thinking_level_not_in_request_when_not_set():
    model = llm.get_model("vertex/gemini-3-flash-preview")

    class MockPrompt:
        prompt = "test"
        system = None
        attachments = []
        tools = None
        schema = None
        tool_results = None

    mock_prompt = MockPrompt()
    mock_prompt.options = model.Options()

    body = model.build_request_body(mock_prompt, None)

    if "generationConfig" in body:
        assert "thinkingConfig" not in body["generationConfig"]


def test_gemini_3_flash_has_all_thinking_levels():
    import typing

    model = llm.get_model("vertex/gemini-3-flash-preview")
    options_class = model.Options

    assert "thinking_level" in options_class.model_fields

    field_info = options_class.model_fields["thinking_level"]
    annotation = field_info.annotation
    args = typing.get_args(annotation)
    thinking_enum = args[0] if args else annotation

    level_values = {e.value for e in thinking_enum}
    assert level_values == {"minimal", "low", "medium", "high"}


def test_gemini_3_pro_has_limited_thinking_levels():
    import typing

    model = llm.get_model("vertex/gemini-3-pro-preview")
    options_class = model.Options

    assert "thinking_level" in options_class.model_fields

    field_info = options_class.model_fields["thinking_level"]
    annotation = field_info.annotation
    args = typing.get_args(annotation)
    thinking_enum = args[0] if args else annotation

    level_values = {e.value for e in thinking_enum}
    assert level_values == {"low", "high"}


def test_gemini_25_flash_has_thinking_budget_not_level():
    model = llm.get_model("vertex/gemini-2.5-flash")
    options_class = model.Options

    assert "thinking_budget" in options_class.model_fields
    assert "thinking_level" not in options_class.model_fields


def test_gemini_20_flash_has_neither_thinking_option():
    model = llm.get_model("vertex/gemini-2.0-flash")
    options_class = model.Options

    assert "thinking_budget" not in options_class.model_fields
    assert "thinking_level" not in options_class.model_fields
