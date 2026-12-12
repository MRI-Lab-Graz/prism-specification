# Contributing

Thank you for helping to extend PRISM. By contributing you agree that your
contribution is licensed as stated in [LICENSE](LICENSE): CC BY 4.0 for
`schemas/`, `terms/` and `specs/`, MIT for `scripts/` and `tests/`.

## Proposing a metric with PRISM Studio or the issue form

The easiest way is the command in PRISM Studio, which builds the proposal from a column of your
sidecar and opens the issue form with the field filled in:

```bash
python prism_tools.py terms propose --sidecar <your sidecar.json> --column <column> --open
```

Without `--open` it only prints the proposal. You can also open the
["Propose a Metric" issue form](https://github.com/MRI-Lab-Graz/prism-specification/issues/new?template=propose-metric.yml) and paste a proposal by hand.
A proposal is one JSON document of at most 50,000 bytes (a GitHub form field holds 65,536 characters),
in **format v2**: the files it adds, each under its repository path.

```json
{"format": "prism-proposal/2",
 "files": {"terms/biosample/dhea-s.json": <parent term>,
           "terms/biosample/dhea-s.saliva.json": <child term>}}
```

* Up to 40 files. Each key is a repository path of the form `terms/<modality>/<id>.json`, a schema patch
  (`patches/<modality>.json`, below) or a family of links (`mappings/<modality>/<family>.json`, next point); nothing
  else is accepted, and a term file name must equal the local part of the term's `TermID`.
* **Links** to other vocabularies (SNOMED, LOINC, ICD-11, Wikidata, ...; the list is `mappings/vocabularies.json`)
  go in a file `mappings/<modality>/<family>.json`: an object of ID -> entry, in the format of
  [specs/mappings.md](specs/mappings.md). The ID is a term of the registry or one the proposal adds, and its family
  is the file name. The bot merges the new IDs into the family's file; an ID that is already mapped is refused (a
  changed link is a maintainer's edit). A proposal of links alone, for terms that exist, is allowed.
* A child term's `Parent` is either an official term or in the same proposal.
* The older format `{"modality": "biosample", "terms": [...]}` is still accepted, limited to two terms.
* A proposal too long for the prefilled link is pasted into the form's text field; nothing is attached.
* Only `prism:` IDs, and none of the fields `Status` and `ReplacedBy` (the maintainer's merge sets them).
* A bot checks it against the current registry (the same rules as below). For trusted authors it opens a
  draft pull request; for everyone else a maintainer takes over. The maintainers may choose a different
  ID or name; your own column name is kept as an alias.
* No GitHub account: save the proposal with `--out proposal.json` (the same command, add `--out`) and send the
  file to a maintainer, who can run
  `python scripts/term_proposal.py check --file proposal.json --terms terms/biosample --schema schemas/stable/biosample.schema.json --out bundle`.

## Proposing an addition to a modality (schema patch)

Sometimes your data needs something an existing modality does not allow yet: a specimen type that is not
in the list, or an extra optional field. A proposal can carry a **patch** for that, as the file
`patches/<modality>.json` of a format v2 document (any modality can be patched, in any of its lists):

```json
{"operations": [
  {"op": "add_enum_values", "path": "Technical.SpecimenType", "values": ["sweat"]},
  {"op": "add_optional_properties", "path": "Technical",
   "properties": {"SweatRate": {"type": "number", "description": "Sweat rate in mg/min"}}}]}
```

* Only additions, with tight limits: at most 20 operations; `add_enum_values` takes at most 20 values
  (lowercase letters, digits and `-`); `add_optional_properties` takes at most 20 properties named like
  `SweatRate`, each with a `type` (`string`, `number`, `integer` or `boolean`) and optionally a
  `description` and an `enum`. Nothing else is accepted, and nothing is ever removed or made required.
* `path` is the dotted name of the field in a sidecar (`Technical.SpecimenType`).
* Values or properties the schema already has are skipped; a patch that adds nothing is refused.
* A term that uses a specimen added by the patch in the same proposal is checked against the extended list.
* The bot prepares the schema release for the maintainer: the previous schema is copied unchanged to
  `schemas/archive/`, the stable schema gets the additions and a bumped patch version (and `$id`), and the
  field tables of the spec page are regenerated. The stable schema file is edited in place, so its diff
  shows only the new version, the new `$id` and the additions. CI then runs the same version check as for
  any schema change.
* Check a patch yourself with `python scripts/term_proposal.py check --file proposal.json --terms
  terms/biosample --schema schemas/stable/biosample.schema.json --out bundle`.

## Released terms only grow

Once a term is in `terms/`, existing projects depend on it: a column with a `Term` inherits `Units`, `DataType`,
`MinValue`, `MaxValue`, `WarnMinValue`, `WarnMaxValue` and `Levels` from it, so a change there can change a
validation result nobody touched. CI (`scripts/check_terms_frozen.py`) therefore rejects, for a released term:

* deleting its file or changing its `TermID`;
* changing any of those seven fields.

Allowed: new terms, and changes to `Label`, `Description`, `Aliases`, links and `AlternativeUnits`. A term whose
definition is wrong is deprecated (`Status: deprecated`, `ReplacedBy`) and a new term is added; projects on the old
term get one warning and keep validating. Merging a change to `terms/` is releasing it (a patch tag).

## Proposing a new metric (term)

A term is one JSON file in `terms/<modality>/`, named after the local part of its ID.

* **Parent term** (the analyte), e.g. `terms/biosample/cortisol.json`:
  `TermID` (`prism:cortisol`), `Level` (`analyte`), `Label`, `Aliases`,
  `Description`, `Status` (`official`).
* **Child term** (the analyte in one specimen), e.g.
  `terms/biosample/cortisol.saliva.json`: `TermID` (`prism:cortisol.saliva`),
  `Level` (`analyte-specimen`), `Parent`, `SpecimenType`, `Units` (UCUM,
  e.g. `nmol/L`), optional `AlternativeUnits`, `MinValue`, `WarnMaxValue`,
  `Equivalents`, `Status`. A code of another vocabulary (for example LOINC) is not a term field: it is a link under `mappings/`.
* **The `prism:` namespace** is `https://w3id.org/prism-specification/terms/`: `prism:cortisol` is
  `https://w3id.org/prism-specification/terms/biosample/cortisol` (`check_terms.expand`). An ID names one
  concept and is unique across all modalities; the modality is part of the URL, not of the ID.
* **Links to other vocabularies** are not part of a term: they live in `mappings/` (see
  "Adding a mapping" below). A `TermURL` key in a term file is refused.

Rules (CI enforces them with `python scripts/check_terms.py`):

* IDs are `prism:<slug>` (or `bids:<name>` when the BIDS specification already
  defines the concept); the slug is lowercase letters, digits and `-` (at most 63 characters, also for the specimen part); a child
  is `<parent>.<specimen>`.
* **An ID is frozen once released.** A wrong name is fixed by changing the
  `Label`, or by deprecating the term (`Status: deprecated`, `ReplacedBy`),
  never by renaming the ID.
* `Group` is optional: a short heading (1-60 characters, one line) under which a list of terms is clustered, e.g. `Air quality`.
* A user's own column name goes into `Aliases`, never into the ID.
* Do not invent clinical ranges or LOINC/SNOMED codes; leave them out unless you can
  cite them in the pull request.

Check your files:

```bash
python scripts/check_terms.py --terms terms/biosample --schema schemas/stable/biosample.schema.json
```

## Proposing a variable of a one-level kind of data

Some kinds of data (for example `environment`) have no sample type: one term is one variable.
Propose it like a metric, but the file is `terms/<modality>/<id>.json` with `Level: "variable"`,
`Label`, `Description`, `Aliases` (the column names) and exactly one of `Units` (a number) or
`Levels` (an object mapping each code to a short label). `CFStandardName` (a CF standard name)
is optional. Check it with `python scripts/check_terms.py --modality <modality>`.

Participant columns (`terms/participants/`, `participants.tsv`) are the exception: a date or a free category has neither
`Units` nor `Levels`. Their names must not be names of a `biometrics` term (`height`, `weight`, `bmi` live there).

## Proposing a new kind of data

If PRISM has no kind of data (modality) for your data yet, open the issue form
"Propose a new kind of data" (or let PRISM Studio fill it in). Give:

- a description: what is measured, with which device or method, how the files are organised;
- a small made-up sample file, pasted as text (at most 50,000 bytes, no real participant data);
- optionally, the existing kind of data that is closest.

A bot checks that the description and sample are there and the agreements are ticked. Then a
maintainer builds the schema, the file-name entry (`entities`) and the specification page in a
normal pull request. PRISM cannot validate this kind of data locally until that pull request is
merged and part of a PRISM release.

## Changing a schema

1. Copy the current `schemas/stable/<name>.schema.json` unchanged to
   `schemas/archive/<name>/<old version>.schema.json`.
2. Edit the stable file and bump its `version` and the version suffix of its `$id`.
3. Run `python scripts/generate_schema_reference.py` to refresh the field tables in `specs/`.

CI (`scripts/check_schema_versions.py`) enforces: files under `schemas/archive/`
are never modified or deleted; a changed stable modality schema carries a bumped
`version`; a bumped version needs the previous version archived as an exact copy.
Run it before opening the pull request:
`python scripts/check_schema_versions.py origin/main HEAD`.
The recipe schema (`recipe.survey.schema.json`) is versioned and archived like the modality schemas.

Within a major version a schema only adds optional things; a file written against an older version
stays valid.

Some changes also need a change in the PRISM validator (prism-studio). Open that
pull request there and mention it here; schema releases are tagged `vX.Y.Z` and
Studio adopts a tag with its sync script.

## Core review

`schemas/stable/entities.schema.json` (filename grammar) and
`schemas/stable/dataset_description.schema.json` need a core maintainer's
approval (see `CODEOWNERS`).

## Instrument templates (`library/`)

A template ships only with the rights holder's statement quoted in `Study.License`, `Study.Source`,
`Study.LicenseChecked` and `Study.LicenseTerms`, no `ItemCount`, `Subscales` or `Reversed`.
`Study.LicenseLanguages` lists the languages the quoted licence statement covers (for example `["en"]`);
every language in the template (`Technical.Language`, `I18n.Languages`, language keys of text) must be in that
list. The evidence names the languages: adding a language is a visible, reviewed edit of that list, and a
translation needs the rights holder's licence for that language. CI enforces this with
`python scripts/check_library.py`; see `library/NOTICE.md`.

All descriptive metadata of a template is English (`Study.Description`, `Construct`, `Reliability`, `Validity`,
`Norming`, `Notes`, `PermissionsNote`, `RecallPeriod`, `Keywords`, `LicenseTerms`, `ArchiveMetadata`,
`AdministrationTime`, `ScoringTime`, `AgeRange`): plain English text, or an object with only an `en` key. Only the
instrument's own text may be in another language: the items' `Description` and `Levels`, `Study.Instructions` and
`Study.OriginalName`; so may bibliographic data (`Authors`, `Citation`, `References`) and the quoted rights-holder
statement in `Study.License`. Inside `ArchiveMetadata`, four sections (by exact key) keep the
original wording of imported Open Test Archive templates: `Durchführung/Instruktion` (the instruction to
respondents and test administrators, instrument text like `Study.Instructions`) and the bibliographic sections
`Wichtige neuere Publikationen`, `Rezensionen` and `Orginalfassung/Anderssprachlige Fassungen`. Everything else in
`ArchiveMetadata` stays English. CI runs a rough check that flags German descriptive text; a quotation in quote marks of up to 300 characters
(such as a quoted German definition) is not counted, a longer quoted passage is. It is a heuristic, so
translate the text rather than trying to get around it.

No string of a template may hold text-extraction artefacts (rule h of `check_library.py`): Latin ligature characters
(U+FB00-FB06, e.g. the single character for "fi" copied from a PDF), the soft hyphen (U+00AD) or zero-width characters
(U+200B-U+200D, U+FEFF). Write the plain letters; umlauts, ss, quotes and the ellipsis are fine.

Every template must also be bibliographically complete (rule g of `check_library.py`): `Study.Authors` a non-empty
list, `Study.Year` an integer and `Study.Citation` a real citation, never a placeholder such as "Official webpage".
Put the primary citation in `Citation`, and further papers, manuals and sourcebook entries in `References`.

## Recipes (`recipes/survey/`)

A recipe of an instrument whose template ships in `library/survey/` (so its licence evidence passed
`check_library.py`) may carry reverse-coding (`Transforms` with only `Invert`) and, per score, `Range`,
`HigherMeans`, `Description` and `Note`, all in our own plain English. A recipe of any other instrument stays
boilerplate: no `Transforms`, no `Note`. The tests check that a recipe agrees with its template (items exist,
`Invert` items are scored items, the `Invert` scale and a sum `Range` follow the items' `MinValue` and `MaxValue`).

## Adding a mapping

A mapping says what an ID is the same as or measures in another vocabulary. It never changes the data
or the ID; the format is in [specs/mappings.md](specs/mappings.md).

1. Put the file at `mappings/<modality>/<family>.json`; the file name is the local part of the ID
   (`mappings/survey/phq9.json`, `mappings/biosample/cortisol.json`). Keys are full `prism:` IDs of that family.
2. Look every URL up yourself in the vocabulary and write who made the link (`Source`), the date you looked
   (`Checked`) and `Status` `unreviewed`. Do not copy codes from memory. Quote no item wording.
3. A new vocabulary is one entry in `mappings/vocabularies.json` (name, URL pattern, label) plus a real
   example URL in `tests/test_vocabularies.py` and a row in the table of `specs/mappings.md`; say in the pull
   request where you looked the pattern up.
4. Run `python scripts/check_mappings.py` and `python scripts/check_terms.py --all`; both must print nothing.
5. A maintainer who has checked the link sets `Status` to `reviewed`.
