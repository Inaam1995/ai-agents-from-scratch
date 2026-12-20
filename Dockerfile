# The image the episodes' Python runs in: Python and the packages in requirements.txt.
FROM python:3.13-slim AS examples
RUN useradd --create-home app
WORKDIR /app/examples
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
    # Claude Code comes inside the SDK package. This makes it a command, for signing in.
    && ln -s "$(python -c 'import claude_agent_sdk, pathlib; print(pathlib.Path(claude_agent_sdk.__file__).parent / "_bundled" / "claude")')" /usr/local/bin/claude
USER app

# The same image again, with Chromium and the system libraries it needs, for the web episodes.
# Playwright's own installer fetches the build of Chromium that matches the playwright package
# in requirements.txt.
FROM examples AS browser
USER root
ENV PLAYWRIGHT_BROWSERS_PATH=/ms-playwright
# libatomic1 is for Playwright's own driver, which this slim image cannot start without.
RUN apt-get update && apt-get install -y libatomic1 \
    && playwright install --with-deps chromium \
    && rm -rf /var/lib/apt/lists/* \
    && chmod -R a+rX /ms-playwright
USER app
