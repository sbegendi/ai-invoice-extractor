`workflow.json` is the exported n8n workflow (Form Trigger → Extract from File → HTTP Request to Claude → Code → Supabase).

To use it: n8n → Workflows → Import from File, then attach your own **Anthropic** and **Supabase** credentials
to the HTTP Request and "Create a row" nodes. No keys are stored in this file.
