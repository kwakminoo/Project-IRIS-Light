package harmony

import (
	"github.com/ollama/ollama/api"
	"testing"
)

func TestIrisPreserveUnparseableOutput(t *testing.T) {
	for _, tc := range []struct {
		name, raw string
		tools     bool
	}{
		{"no_schema_array", `[{"function":"example","parameters":{"n":4}}]`, false},
		{"no_schema_text", "###TRANSFER###", false},
		{"invalid_escape", `{"text":"cost \$5"}`, true},
		{"incomplete_json", `{"text":"unfinished"`, true},
	} {
		t.Run(tc.name, func(t *testing.T) {
			h := NewHarmonyMessageHandler()
			var tools []api.Tool
			if tc.tools {
				tools = []api.Tool{{Type: "function", Function: api.ToolFunction{Name: "echo"}}}
			}
			h.Init(tools, nil, nil)
			content, thinking, calls, err := h.Add(" to=functions.echo<|channel|>commentary<|message|>"+tc.raw+"<|end|>", true)
			if err != nil || content != tc.raw || thinking != "" || len(calls) != 0 {
				t.Fatalf("content=%q thinking=%q calls=%v err=%v", content, thinking, calls, err)
			}
		})
	}
}

func TestIrisValidToolStillNative(t *testing.T) {
	h := NewHarmonyMessageHandler()
	h.Init([]api.Tool{{Type: "function", Function: api.ToolFunction{Name: "echo"}}}, nil, nil)
	content, _, calls, err := h.Add(" to=functions.echo<|channel|>commentary<|message|>{\"text\":\"hello\"}<|end|>", true)
	if err != nil || content != "" || len(calls) != 1 || calls[0].Function.Name != "echo" {
		t.Fatalf("%q %v %v", content, calls, err)
	}
	value, ok := calls[0].Function.Arguments.Get("text")
	if !ok || value != "hello" {
		t.Fatalf("argument changed: %v", value)
	}
}
