PYTHON ?= python3
DIST_DIR := dist
PDF_OUT := $(DIST_DIR)/aws-cookbook.pdf
EPUB_OUT := $(DIST_DIR)/aws-cookbook.epub

.PHONY: all diagrams pdf epub check covers clean

all: check pdf epub
	$(PYTHON) scripts/verify_book.py

covers:
	python3 scripts/generate_covers.py

diagrams:
	node scripts/render_drawio_svg.mjs

check:
	$(PYTHON) scripts/verify_book.py

pdf:
	mkdir -p $(DIST_DIR)
	$(PYTHON) scripts/export_pdf.py . -o $(PDF_OUT) --offline -v

epub:
	mkdir -p $(DIST_DIR)
	$(PYTHON) scripts/export_epub.py . -o $(EPUB_OUT)

clean:
	rm -rf $(DIST_DIR)/*.pdf $(DIST_DIR)/*.epub
