# REFI-QDA Codebook schema

`Codebook.xsd` is the official QDA-XML 1.0 codebook schema of the Rotterdam Exchange Format Initiative
(REFI, https://www.qdasoftware.org), release date 5 October 2017, "licensed under the MIT license, Copyright 2019 REFI".
Its copyright and permission notice is kept unchanged at the top of the file (see also ATTRIBUTIONS.md).

Provenance (checked 2026-12-11): the REFI site links the implementation files through a Tresorit share that cannot be
fetched by script, and schema.qdasoftware.org did not answer. The file was therefore taken from a public copy that keeps
the original REFI header (github.com/ChristianKahmann/ilcm_Shiny, data_import/refi/xsd/Codebook-mrt2019.xsd) and
compared with two other public copies (openqda/refi-tools docs/schemas/codebook/v1.0/Codebook.xsd and
mrhallonline/TranscriptSeek src/transcriptseek/schemas/Codebook.xsd): after removing comments and annotations, all
three are identical.

The test suite validates every `.qdc` that `qual_exchange.py export-codebook` writes for its fixtures (needs lxml;
CI installs it from requirements-test.txt).
