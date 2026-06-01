# Tailwind CSS build
# Uses tailwindcss from PATH (Docker) or local binary (host dev)
# Download local: curl -sL https://github.com/tailwindlabs/tailwindcss/releases/download/v3.4.17/tailwindcss-linux-x64 -o tailwindcss && chmod +x tailwindcss

TAILWINDCSS := $(shell command -v tailwindcss 2>/dev/null || echo ./tailwindcss)

.PHONY: css css-watch

css:
	$(TAILWINDCSS) -i static/css/tailwind.input.css -o static/css/tailwind.out.css --minify

css-watch:
	$(TAILWINDCSS) -i static/css/tailwind.input.css -o static/css/tailwind.out.css --watch
