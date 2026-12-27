# The agent

## How the agent answers
The agent first decides whether a question needs the database, the project documents, or cannot be answered. For database questions it writes one SQL query, runs it, retries once if it fails, and answers from the result. For questions about the project it answers from the closest document sections.

## How the database is protected
The agent connects with a read-only database role that can only select from the analytics tables. It can run one statement at a time, each limited to 5 seconds and 200 rows. The database enforces this, so a bad or malicious query is blocked even if the language model writes it.
