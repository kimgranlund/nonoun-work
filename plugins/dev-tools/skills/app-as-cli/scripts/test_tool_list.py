"""Compare inline and shared input schemas for a tool that places a quadrilateral."""

import json
import unittest
from copy import deepcopy


def point():
    return {
        "type": "object",
        "properties": {
            "x": {"type": "number"},
            "y": {"type": "number"},
            "label": {"type": "string"},
        },
        "required": ["x", "y"],
        "additionalProperties": False,
    }


def tool(shared):
    corners = ["topLeft", "topRight", "bottomRight", "bottomLeft"]
    schema = {
        "type": "object",
        "properties": {name: {"$ref": "#/$defs/point"} if shared else point() for name in corners},
        "required": corners,
        "additionalProperties": False,
    }
    if shared:
        schema["$defs"] = {"point": point()}
    return {"name": "place_quad", "input_schema": schema}


def expand(tool):
    """Resolve only this example's direct local references on corner properties."""
    schema = deepcopy(tool["input_schema"])
    definitions = schema.pop("$defs", {})
    for name, prop in schema["properties"].items():
        if prop == {"$ref": "#/$defs/point"}:
            schema["properties"][name] = definitions["point"]
    return schema


class ToolListTest(unittest.TestCase):
    def test_smaller_tool_keeps_the_schema(self):
        inline, shared = tool(False), tool(True)
        self.assertLess(len(json.dumps(shared)), len(json.dumps(inline)))
        self.assertEqual(expand(inline), inline["input_schema"])
        self.assertEqual(expand(inline), expand(shared))

    def test_missing_optional_field_changes_the_schema(self):
        shared = tool(True)
        del shared["input_schema"]["$defs"]["point"]["properties"]["label"]
        self.assertNotEqual(expand(tool(False)), expand(shared))


if __name__ == "__main__":
    unittest.main()
