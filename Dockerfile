# The image the episodes' Python runs in: Python and the packages in requirements.txt.
FROM python:3.13-slim
RUN useradd --create-home app
WORKDIR /app/examples
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
    # Claude Code comes inside the SDK package. This makes it a command, for signing in.
    && ln -s "$(python -c 'import claude_agent_sdk, pathlib; print(pathlib.Path(claude_agent_sdk.__file__).parent / "_bundled" / "claude")')" /usr/local/bin/claude
USER app
