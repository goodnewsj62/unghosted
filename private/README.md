# Your private files

Git ignores everything in this folder except this README. In `backend/`, run `uv run unghosted setup` to create the files.

| File or folder | What it holds | Required |
|---|---|---|
| `facts.yaml` | Country, time zone and rates | Yes |
| `settings.yaml` | Roles, skills, regions, budget and limits | Yes |
| `profile.yaml` | Work history and achievements. Drafts may only claim what is here | Yes |
| `companies.yaml` | Companies whose job boards to watch | Yes |
| `answers/` | Application answers you approved | No |
| `writing-samples/` | Messages and cover letters in your own voice | No |
| `cv/` | CV files | No |
| `data/` | Database, email data and caches | Created for you |
| `logs/` | Run logs and saved LLM calls | Created for you |
| `browser/` | Browser session and screenshots | Created for you |

See [`examples/`](../examples) for the format of each YAML file. API keys go in `.env`, not here.

**Back this folder up yourself.** Git does not keep a copy of it.
