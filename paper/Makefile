PAPER = main

.PHONY: all watch clean distclean

all:
	latexmk -pdf -interaction=nonstopmode $(PAPER).tex

watch:
	latexmk -pdf -pvc -interaction=nonstopmode $(PAPER).tex

clean:
	latexmk -c

distclean:
	latexmk -C
