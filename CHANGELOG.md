# Changelog

## 0.75.0 — 2026-12-31

- **The managed texts say that the authors of a commit are people**, that
  each clone needs the hook once, and that `--credited` is for whoever
  decides the release. The refusal arrived in 0.74.0, and an agent learned it
  only by meeting it. `adopt` says of the hook it proposes that it refuses a
  commit crediting a coding tool too, the README has the two commands to run
  before a push, and `docs/conventions.md` says why a push run directly over
  ssh can go through unread.
- **Built on maelys-cli v0.16.3 and agent-cli-spec v2.24.0** (from v0.16.0
  and v2.23.0). The help of a command names the words an operand or an
  option takes, `One of: bash, zsh, fish.`, and the usage of `help` and of
  `version` names `--help` and `--version`. The script `completion SHELL`
  prints marks the rendering options, which changes nothing it offers here:
  no command of this program is a stream. The commands, `describe`, the
  refusals and the exit codes are the same, and the kit of 2.24.0 passes.
- **Impact.** [asks: nothing] [writes: nothing] Nothing for a product to do.
  Its next adoption rewrites the managed block of `AGENTS.md` and
  `CLAUDE.md` and the skill, which say that the authors of a commit are
  people, that each clone needs the hook once, and who may add `--credited`:
  a change to a managed text, hence a minor.

## 0.74.0 — 2026-12-31

- **A commit that credits a coding tool is refused before its push and
  before a release.** A tool named as author, committer or co-author, or the
  `Generated with` line it signs with: `outgoing` and the pre-push hook
  refuse the commit, `check` notes it, and `cut` refuses the release that
  would publish it, unless `--credited COMMIT` names it, which the pull
  request then says. Such a line was published in a tag from a machine where
  the tool's setting had not been turned off. A tool is known by its whole
  address or login, or by a name no person has: a person called Claude, or
  whose mailbox holds the word, is an author like any other. `outgoing`
  returns `credited`, and so does `cut` when the word is used.
- **`hook` recognises a hook an earlier version wrote** by what it runs, and
  says it is there; it compared the comment as well.
- **Impact.** [asks: nothing] [writes: nothing] A hook already in place
  applies the rule as soon as this version is installed; a first push to a
  mirror, which sends what a release already published, passes it with
  `--no-verify`. A product with commits that credit a tool and that no
  version tag carries is refused by `cut` until each is named with
  `--credited`.

## 0.73.0 — 2026-12-27

- **Built on maelys-cli v0.16.0 and agent-cli-spec v2.23.0** (from v0.12.3
  and v2.21.0). **An option in front of the command no longer names a
  command**: `maelys-release --format json check DIR` ran `check` and is now
  refused with `INVALID_COMMAND`; write `maelys-release check DIR --format
  json`. The same holds between the two words of `completion install`:
  `completion --apply install zsh` is refused, `completion install zsh
  --apply` is not. Global options followed by `--help` or `--version` still
  answer. An empty line is the help, exit 0, where it was a refusal. A
  refusal of the line says its cause in `error.issues`: one entry, with a reserved code and
  the option or operand at fault. Those lines aside, `error.code`, `message`
  and `hint` do not change. The completion scripts change:
  `maelys-release completion install SHELL --apply` refreshes an installed
  one. The catalog is the same, and `docs/cli.md` and
  `docs/cli-contract.json` are regenerated without a difference; the kit of
  2.23.0 passes.
- **Impact.** [asks: nothing] [writes: nothing] Nothing in what the socle
  installs or generates writes a line that is now refused. A script of your
  own that does moves its options after the whole command, which every
  earlier version accepts too.

## 0.72.0 — 2026-12-26

- **A product may name the checks a tag needs, and the workflow a hand
  starts.** Any single check satisfied the wait of `cut`: one that starts by
  itself and ends in a minute let a tag be signed while a matrix started by
  hand had not begun. `[cut]` of `maelys-release.conf` now takes `require
  NAME`, one per check, as GitHub shows it, and `by-hand WORKFLOW`. `cut`
  waits until each named check has succeeded, skipped not being enough, on
  the release commit and on the merge commit; the plan gives the command
  that starts the workflow on each commit that needs it, `cut` repeats it
  when the commit exists, and a wait that ends without them names what is
  missing. The names are read from the commit itself, never from the working
  tree. `cut` starts nothing itself. `check` refuses a `by-hand` that no
  hand can start. `declarations` returns the two as `byHand` and
  `requiredChecks`.
- **Impact.** [asks: nothing] [writes: nothing] A product that declares
  neither sees no change, except that `cut` now refuses a
  `maelys-release.conf` it cannot read, which it used to ignore. One that
  wants them adopts this version first: an older socle refuses the two
  words, in the product's own CI as well. The next adoption rewrites the
  managed block of `AGENTS.md` and `CLAUDE.md` and the skill, which say that
  a workflow `cut` names is started by whoever cuts the release, and how a
  refused run is run again: a change to a managed text, hence a minor. The
  `RELEASING.md` a repository without one receives says it too.

## 0.71.1 — 2026-12-26

- **`cut` no longer refuses a repository whose checks are started by hand.**
  0.71.0 refused a release when no workflow starts by itself on the release
  commit or on the merge commit. A run started by hand registers its checks
  on the head of its branch, and `cut` waits on them as on any other: the
  refusal closed a way that 0.70.0 left open to a product whose CI runs on
  pull requests and by hand but on no push. Such a workflow is now a note,
  which says on which branch to start it, when, and that `--timeout` must
  cover the whole run, from the moment `cut` starts waiting. A workflow that
  asks for an input with no default, as a product's `release.yml` does to
  replay a tag, is not counted; any other that a hand can start is, whether
  or not it checks the repository. What `cut` signs on is unchanged: checks
  that passed on that exact commit.
- **Impact.** [asks: nothing] [writes: nothing] A product whose CI is started
  by hand can be cut again: start it on `release/vX.Y.Z` while `cut --apply`
  waits, then on the base branch once the pull request is merged.

## 0.71.0 — 2026-12-26

- **The plan of `cut` says whether a workflow starts on the commits it
  waits on.** A product whose CI ran by hand learned it from `--apply`: the
  release's pull request opened, thirty minutes of "no check registered
  yet" followed, then a refusal with the pull request left open, and `cut
  --tag` would have done the same on the merge commit. The plan, and
  `--apply` before it writes anything, now read `.github/workflows` for the
  two: a pull request into the base branch or a push of the release branch
  for the release commit, a push to the base branch for the merge commit,
  each carrying `VERSION`, and `CHANGELOG.md` when the entry is committed
  with it. The branch, `types` and paths filters are read with GitHub's
  patterns, a push filtered on tags alone starts no branch, and
  `pull_request_target`, which runs on the base, is not counted. A line says
  which workflow starts on each; none refuses, with the trigger to add. A
  refusal needs every workflow read: one whose `on` this reader cannot
  follow, a paths filter only what `[cut] after-version` rewrites could
  cross, or a merge queue, is a note. A check posted by an application
  outside `.github/workflows` is not read; none in the fleet is.
- **Impact.** [asks: nothing] [writes: nothing] A product whose CI runs by
  hand, on a label alone, or behind a paths filter that `VERSION` never
  crosses, is refused by `cut` before it writes, where it was refused after
  its timeout with a pull request left open.

## 0.70.0 — 2026-12-20

- **`tap.yml` installs the published formula as a new user does.** Since
  Homebrew 6.0.0 a formula of an untrusted tap does not load, and `brew
  install maelys-dev/tap/NAME` trusts `NAME` alone: a dependency in the same
  tap, `=> :build` included, stops it. The bottle jobs trust the taps they
  work with, so maelys-datalog 0.8.0 went out with green bottles and a
  documented command that failed. The new job `user-install` runs the
  command on each bottle runner, with neither the tap nor any trust. It reads
  in the published formula whether the install must succeed, or be refused
  over trust and succeed after `brew trust`, ends with `brew test`, and fails
  when Homebrew does anything else. It runs on the real tap, after the
  publication: it reports and holds nothing back. A private repository and a
  run that pushed nothing skip it.
- **`check` notes a README whose install command Homebrew refuses.** When a
  formula depends on another one of the tap and the README installs it
  without `brew trust maelys-dev/tap`, a note names the formula, its
  dependencies and the line to add. It is read from the `depends_on` of the
  templates. The new selector `untrusted-install` asks the same question for
  an Impact line.
- **Impact.** [asks: untrusted-install] [writes: nothing] Your formula
  depends on another one of the tap, and `brew install` alone fails for a new
  user since Homebrew 6.0.0: write `brew trust maelys-dev/tap` before it in
  the README, and wherever else you document the installation. Every product
  with a formula and a public repository gains a job at the end of its
  release, which reports and blocks nothing.

## 0.69.0 — 2026-12-14

- Install Bash, Zsh and Fish completion with `completion install SHELL --apply`.
  The default plan lists the files and their changes. An installation manages
  its own startup block where needed and prints the exact command to activate
  the catalog in the current shell.
- **Impact.** [asks: nothing] [writes: completion install] Existing products
  require no change. The new command writes only the operator's shell setup
  when invoked with `--apply`.

## 0.68.0 — 2026-11-13

- **`cut --left PATH`: a file that keeps the old version as history.**
  The audit of `cut` refused any file the previous bump moved the version
  in and that still held the old one, and nothing could lift the refusal:
  a product's study that moved `0.21.0 -> 0.22.0` with its bump, and now
  says which `VERSION` it was verified on, stopped the cut of `0.23.0`, with
  falsifying the line or cutting outside the tool as the only ways out.
  `--left PATH`, repeatable, names such a file for one release. It is
  accepted only for a file the audit would refuse — a carrier of the
  previous bump, in the tree, holding the old version and not the new —
  and refused anywhere else, so it cannot outlive its release; it is judged
  again after `[cut] after-version`, which must not rewrite, empty or
  remove the history it keeps; and each line it covers is cited in the
  audit and in the description of the pull request. A run that resumes an
  open pull request notes that the word is not judged there. A refused carrier is now cited by line,
  and the refusal names `--left` beside `after-version`.
- **The plan of `cut` says what `--apply` will refuse.** It noted that a
  carrier would stop `--apply`, and said `ready: true` with exit 0. It now
  holds the audit on the tree as it is, beside the signing lines rather
  than after them: without `[cut] after-version`, a carrier still holding
  the old version makes the plan refuse, `ready: false` and exit 2, as
  `--apply` would; with it, the plan names each
  carrier `--apply` will judge after the command and stays ready. A product
  whose plan was ready is unchanged unless its next cut would have refused.
  The result of `cut` declares `left` and the `bump` it already returned.
- **Impact.** [asks: nothing] [writes: cut] Nothing for a product to do:
  its next adoption rewrites the managed block of `AGENTS.md` and
  `CLAUDE.md` and the skill, which say that what the plan says of the
  files the last bump moved the version in is about what was prepared,
  and name `--left` — a change to a managed text, hence a minor. `cut`
  writes one thing more on GitHub: with `--left`, the pull request's
  description cites the lines it covers.

## 0.67.0 — 2026-11-08

- **The tag gate can be called alone: `verify-tag.yml`.** A product that
  deploys its own way — a site or a Worker, whose mechanism is `custom` —
  could deploy from a signed tag only by copying what `release.yml`'s
  `verify` job checks, and the copy would have diverged at the socle's
  first correction. The checks now live in one file,
  `.github/scripts/verify-tag.sh`, and two workflows run it: `release.yml`,
  whose `verify` job keeps its steps, their names, the matrix and every
  refusal's words, and the new reusable `verify-tag.yml`, which a product
  calls before its deploy job and whose outputs are the tag, the version
  and the commit. Both fetch the script from the socle at the commit their
  job runs, as they read `share/allowed-signers`, and the step that fetches
  it is the same in both. `release.yml` does not call `verify-tag.yml`:
  nesting a reusable workflow inside one a product calls rests on what
  GitHub resolves two levels down, which was measured nowhere. The gate
  reads its pin where its caller writes it — the caller's `uses:` of
  `verify-tag.yml`, in the workflow GitHub names as `github.workflow_ref` —
  holds no secret and asks for `contents: read` alone. `docs/conventions.md`
  says how a deployed product fits the conventions: `VERSION` may stay at
  `0.0.0` while it deploys from a branch, and deploying from a tag is the
  gate, an environment `release` limited to `v*` that the product sets
  itself — `protect` arms it only for a product the socle releases — and
  `cut`. Three things `release.yml` does differently: the socle commit
  is checked and the gate fetched before the tag is read, so a run with no
  socle commit says so first and a gate that cannot be read is a refusal of
  its own; the pin is read on a `uses:` line, never in a comment, and every
  such line must name the same commit; and the base64 decoding reads its
  input on stdin, which a macOS runner's `base64` also accepts. `adopt`
  and `check` neither read nor move a product's `verify-tag.yml` line: a
  product that calls the gate moves its pin itself.
- **Impact.** [asks: nothing] [writes: nothing] Nothing for a product the
  socle releases: its `release.yml` runs the same checks, with the same
  words. A `custom` product that deploys from a tag may call
  `verify-tag.yml`, and moves that pin itself.

## 0.66.0 — 2026-11-06

- **`declarations` draws each workflow's job graph.** Every record of
  `workflows` gains `graph`, one node per job in file order — its id, its
  `name` when that is a plain value and not an expression, the jobs of the
  same file its `needs` names, whether it has an `if`, and the workflow its
  job-level `uses` calls — and `graphUnresolved`, what could not be read.
  A fleet observer draws each product's workflows from this without
  reading a release-mechanism file itself. Only a job's own keys are read,
  never a step's or a `with:`'s. A `needs` holding an expression, or naming
  no job of the file, is not drawn as no dependency: it is named under
  `graphUnresolved`. A call of the product's own `./.github/workflows/` is
  followed one level; a call of the socle is followed only when it names
  the commit of the socle answering — a checkout whose workflows hold no
  change, or an archive whose `INSTALLED.pin` carries it — and is
  otherwise named as read by another socle. Any other call stays unread
  and says so. `jobs` and every other field are unchanged.
- **`docs/conventions.md` no longer says maelys-platform's documentation
  policy names the old pin layout.** The sentence was written on
  2026-09-09 when `migrate` stopped writing `adapter/<PRODUCT>_PIN`, and
  the policy was corrected that same day: it names
  `dependencies/<product>.pin` and calls `adapter/<NAME>_PIN` a drift. A
  paragraph inserted later had also left the sentence under the bullet on
  `--apply`, far from the pin it was about.
- **Impact.** [asks: nothing] [writes: nothing] Nothing for a product to
  do. A reader of `declarations` finds two more members on each workflow;
  the rest is documentation.

## 0.65.1 — 2026-10-25

- **Built on maelys-cli v0.12.3 and agent-cli-spec v2.21.0** (from v0.10.0
  and v2.19.0). The command line gains the global option `--lang TAG`
  (also `MAELYS_CLI_LANG` and the locale) that chooses the language of the
  human text; the socle declares no translation, so its text stays in
  English whatever is asked, and what an agent reads never changes. The
  framework reads `argument.pattern` itself, in linear time; the socle
  declares no pattern of its own. A repeatable option is spelled
  `--depends DEPENDENCY...` in the usage, as C spells it. `docs/cli.md` and
  `docs/cli-contract.json` are regenerated; the kit of 2.21.0 passes.
- **Impact.** [asks: nothing] [writes: nothing] Nothing for a product to
  do. A product's reference is generated by the maelys-cli its own pin
  names.

## 0.65.0 — 2026-10-24

- **`migrate --site URL` names the product's site in the README.** Without
  a public destination the pointer could only say the prose left, and the
  report asked a hand to point the README at the product's site, which
  datalog's README needed. With `--site`, the pointer reads `The
  documentation of PRODUCT is at <URL>.` and the destination's visibility
  is not even asked. The socle reads no inventory: maelys-platform declares
  each site in `inventories/web-sites.json` and passes the product's. The
  URL must be `https`, and may not name the documentation repository.
  `site` appears in the plan, and the `migrated-readme` selector reads the
  new pointer as it reads the two others.
- **Impact.** [asks: nothing] [writes: migrate] Nothing for a product to
  do. maelys-platform may pass `--site` from its inventory when it lists a
  product's prose.

## 0.64.8 — 2026-10-24

- **`publish` says the artifacts expired, and how to replay.** `build`
  hands its archives to `publish` as artifacts kept one day, and the
  release environment can hold `publish` for thirty. Approved after the
  day, the download found nothing and succeeded, and the assembly failed on
  a missing `*.sha256` that named no cause. A step between the two now
  names the targets whose artifact is gone, says nothing was published, and
  gives the replay on the tag, `gh workflow run release.yml --repo REPO
  --ref vX.Y.Z -f tag=vX.Y.Z`; the replay builds again and waits for a new
  approval, to be given within the day. The retention stays one day:
  nothing deletes the artifacts after a publication, since that would take
  `actions: write`, which a caller does not grant, and a longer retention
  would keep every release's archives that long.
- **`migrate` takes a link out of a sentence and leaves the sentence.** The
  README rewrite dropped every line that named a document that left, so a
  link inside a paragraph took the line of prose with it, and the README of
  datalog lost the middle of six sentences. A line that was a link -- an
  item of a list or a row of a table led by one, a reference definition --
  is still what the one pointer replaces; a link inside a sentence loses
  its link and keeps its text, as `migrate` already did in every other
  Markdown file, and a reference to a definition that went keeps its text
  too. A path the README names in prose stays as it was and is reported
  with its line, whether or not `[docs] named` is declared: the README
  never names the destination.
- **`migrate` reads a link from the file that carries it.** It compared a
  target with `docs/x.md` as written, so the documents that stayed under
  `docs/` kept their relative links (`x.md`, `../docs/x.md`) to the ones
  that left, a link with an anchor (`docs/x.md#part`) escaped too, and
  nothing reported either. A link is now resolved against its own file,
  anchor and `./` included, in the README as in every other Markdown file.
- **A moved document's link to a file that stays names that file where it
  stays.** A relative link from the prose to `../src/...`, `../include/...`
  or a document that does not move named nothing in the documentation
  repository: datalog carried eighteen, rewritten by hand. Each becomes a
  link to the file of the product on its forge, at the tag the prose was
  taken from, or at its commit past the tag; a link between two moved
  documents stays relative. A product whose origin is not on the forge
  keeps them, and each is reported (`outwardLeft`). The forge says what
  that page is (`Forge.file_url`).
- **Impact.** [asks: migrated-readme] [writes: migrate] A product migrated
  with 0.64.7 or earlier may carry three marks of it: a README paragraph
  that lost a line where it linked a document that moved (read the commit
  `docs: the prose leaves this repository`, or `moves to`, for removed
  lines that were prose, and put them back without the link); a document
  left under `docs/`, or a changelog, still linking one that left; and, in
  the documentation repository, a moved document linking `../src/...` or
  another file of the product that is not there. The release reads the
  new step of `publish` once a product pins this version; until then,
  approve within 24 hours of the tag, or replay as above.

## 0.64.7 — 2026-10-24

- **Built on maelys-cli v0.10.0 and agent-cli-spec v2.19.0** (from v0.7.0
  and v2.15.1). The help of the socle is laid out for a person: a command's
  page gives a usage where the optional options are `[options]`, its
  purpose and what changes what the reader types; `EFFECT` and `OUTPUT`
  leave it, and the whole usage stays in `describe`. `help conventions` is
  refused (`INVALID_COMMAND`): the general help gives the global options
  whole. `describe` carries `x-maelys-summary` and `x-maelys-guidance`, and
  the texts of the built-ins change, so `docs/cli.md` and
  `docs/cli-contract.json` are regenerated. The kit of 2.19.0 passes; it
  says it cannot judge the help of a family and the examples of a command,
  since the socle declares neither.
- **Impact.** [asks: nothing] [writes: nothing] Nothing for a product to
  do. A product's reference is generated by the maelys-cli its own
  `dependencies/maelys-cli.pin` names, whose generator reads the same
  arguments from v0.7.0 to v0.10.0: a product moves to maelys-cli 0.9.0
  when it chooses, as its `docs/migration.md` says.

## 0.64.6 — 2026-10-18

Three readings that said more than they knew, named when 0.64.2 and 0.64.3
were cut and left for later.

- **`preflight` says a branch is open only in GitHub's words for one.** It
  said the default branch was not protected on any 404, and the
  `classic-protection` selector answered no: a token that may not read the
  protection (`Not Found`) and a branch that is not there (`Branch not
  found`) included. `protect` tells them apart since 0.64.2. Only `Branch
  not protected` is an open branch now; any other 404, and a 404 on the
  rules of a branch, which GitHub answers with `[]` where none applies, is
  a refusal to say, reported as a 403 is, and the selector says it does
  not know. The guard of `adopt` already read only what answered.
- **A check a ruleset requires from any source stays so.** A write of a
  ruleset gave a check bound to no app the app its neighbours were bound
  to: if another app, or the status API, reported it, every pull request
  then waited for a report that never came. A check the ruleset carries
  keeps what it has, bound or not; a new one still takes the app its
  neighbours carry most often.
- **A name that is not UTF-8 in the working tree alone is not said to be
  tracked.** `cut` refused such a file, which `git status` lists with `??`,
  by saying the repository tracked it, and whoever read it looked in the
  history for a file that was never there. The refusal says the working
  tree holds it and nothing tracks it.
- **Impact.** [asks: nothing] [writes: protect] Nothing for a product to
  do. `protect` writes a ruleset without binding a check that was bound to
  no app; `preflight` notes it cannot read a protection where it said the
  branch was open.

## 0.64.5 — 2026-10-18

- **The forge is one object.** What named GitHub stood in nine places:
  the pattern that reads `owner/name` from a remote, the hosts a
  repository URL may carry, the clone base and its variable typed four
  times, the URL of a tap, and the four commands of `gh` that are not a
  GET of its API, in `cut` and `rehearse`. They stand in `forge.py`, as
  one interface and GitHub as its implementation, and every probe for
  `gh` asks the forge whether it is available. Every answer is still a
  call on the host, argument for argument: the two recorded references
  replay with no difference, and no message, exit code or member moves.
  The readings of `github.py` are reached the same way and keep their
  REST paths; they are the next thing to put behind the interface. The
  first step of hosting the fleet elsewhere without a second socle: the
  conventions say what the forge is, under "The forge".
- **The entry point holds no command.** `bin/maelys-release` was 2 464
  lines: the catalog of the command line, the reading of a product -- one
  function of 529 lines --, the staging of its files, the identity of the
  running socle, the Impact lines, and the handlers of five commands.
  They stand in the package now: `reading`, `staging`, `socle_origin`,
  `impacts`, `cli_reference`, `product_workflows` -- the readers of a
  product's workflows, which lived in the module of `check` while modules
  below it needed them -- and one module per command under `commands/`.
  The context an entry point hands the package is what only it can know,
  the root and the version of the socle it runs from: an installed copy and
  a checkout loaded in one interpreter must each read their own. The
  services it carried while the extraction was under way are package
  functions that take it. The command line stands apart in `cli/`: the
  program, the catalog of commands and their output schemas, and the text
  of each result, built for one entry point by `catalog.build(context)`.
  The entry point is 63 lines: it finds the socle it belongs to, builds
  the context and the program, and runs it. The suite reads what it tests
  where it lives, in the package, and the entry point only for what the
  entry point is. The two recorded references replay with no difference
  and `describe` is byte-identical.
- **One rule, one function.** `read_declarations`, what the socle reads of
  a product, was one function of 529 lines. It is 29 now: the declaration,
  then each rule in turn -- VERSION, the packager, the changelog, the
  formulas, the pins and what they ask of a build, the documentation
  name, the declaration file, the channels -- each a function of its own,
  moved verbatim and called in the order the checks are reported in. The
  two largest parts of the declaration file's reading, `[dependencies]
  apart` and `[runners]`, are rules of their own too, called inside the
  same refusal of a value they were in. The recorded references replay
  with no difference.
- **Impact.** [asks: nothing] [writes: nothing] Nothing for a product to
  do: no workflow, no managed file and no behaviour moves.

## 0.64.4 — 2026-10-15

- **The bottle of an update sees one formula of its name.** The bottle
  job of `tap.yml` taps the shared tap for the product's dependencies and
  builds the candidate from a staging tap: the shared tap still holds the
  release before, under the same name. Homebrew looks a formula up by its
  short name while it fixes the linkage of a library it has just built,
  and two of them stop it after the build with
  `TapFormulaAmbiguityError` -- both macOS bottles of
  libmaelys-datalog 0.23.0 did. It happens on every update of a product
  that ships a library, never on a first release, and never on a product
  that builds a program alone, which is why no release before had met it.
  The job now sets the shared tap's formula of that name aside in the
  runner's copy of the tap before it builds, keeps it aside through the
  pour and the test, and puts it back in a last step that always runs:
  the dependencies still come from the shared tap. Held by tests that run
  the job's three steps against a Homebrew that finds formulas the same
  way -- an update, a first release, a build that fails -- and that show
  the same step, less what sets the formula aside, stopping as it did.
  Not yet run where it failed: the release of a library whose previous
  version is in the tap.
- **Impact.** [asks: nothing] [writes: nothing] Nothing for a product to
  do: a reusable workflow, taken at the next adoption. A product whose
  publication stopped this way replays its tap jobs on the existing tag
  once it has adopted the version that carries this.

## 0.64.3 — 2026-10-12

- **`fuzz` and `sanitizers` take the carried bundles, as the legs of
  `check` do.** `check-product.yml` handed `carried_dependencies` to the
  legs of `check` only: the two other jobs were held to run where the pins
  are read. That is true of a runner that keeps a credential and false of
  one made for a single job, which holds none: there the legs of `check`
  have the bundles, and `fuzz` and `sanitizers`, on the same runner, are
  left to clone the private pins from their repositories with nothing to
  read them. Both now download the artifact and set
  `MAELYS_DEPENDENCY_BUNDLES` before the pinned checkouts, under the same
  condition: nothing changes for a call that carries nothing, and a job
  whose runner could read the pins now clones the carried ones from their
  bundles, checked by the pinned commit as any clone. This was read on the
  workflow and has not run on a product yet, the failure no more than the
  correction: the trial is a product whose x86_64 jobs run on single-job
  machines. One thing changes for a product that carries, read on the
  workflow as the rest was: the artifact is kept one day, so `fuzz` or
  `sanitizers` run again alone after that find it gone and stop at its
  download, as a leg of `check` already did, where they cloned from the
  repositories before.
- **The cost test of the privacy guard takes the least of three
  readings.** It compared two single measurements of a few hundredths of
  a second, and failed again on a shared runner, on the release commit of
  0.64.2, at 0.224 s against a bound of 0.205 s: the reading had not
  changed, and the same commit passed when its job was run again, as the
  commit of 0.64.0 had. Both bounds stay as they are; each measurement is
  now the least of three.
- **Impact.** [asks: nothing] [writes: nothing] Nothing for a product to
  do: a reusable workflow, taken at the next adoption. A product that
  carries will see `fuzz` and `sanitizers` clone the carried pins from
  their bundles.

## 0.64.2 — 2026-10-12

What 0.64.1 named and left: three readings, two writes of `protect`, and
the trial of `protect --apply` on a repository, which 0.64.1 had not made.

- **`protect` takes a 404 for an absence only where GitHub says so.** A
  404 on the protection of a branch was read as "no protection" whatever
  it said, and a 404 on the rules of a branch as "no ruleset": the whole
  protection could be put on a reading that was not one. Read on GitHub:
  a branch without protection answers `Branch not protected`, a branch
  that does not exist `Branch not found`, a repository that is not there
  or not the reader's to see `Not Found`, and the rules of a branch
  answer `[]` where none applies, never a 404. Only the first is an
  absence; every other 404 on the protection, and any on the rules, is
  unread, as a 403 is, and nothing is written. Where the rules are unread
  the plan no longer says the branch is not protected. `preflight` and
  the guard of `adopt` read a 404 as they did. The recorded API reference
  keeps the words of a 404, which it had not: without them it could not
  say which of these states it held.
- **Of several rulesets, `protect` writes the one that carries the
  socle's checks.** It wrote the first that required any check, whichever
  carried the socle's, and then failed its own read-back on every run. It
  writes the one ruleset that carries a check of the socle, wherever it
  is listed; where more than one does, it refuses and writes none. The
  ruleset written receives its own checks and the socle's: a check that
  another ruleset requires is not added to it, and is never said to be
  dropped by a write that cannot reach it; one that nothing produces
  keeps the exit at 2, in the plan as under `--apply`. A repository with
  one ruleset, or none, is written as it was, the reading of a ruleset
  beside a classic protection included.
- **A job line that ends in a comment is a job line.** `  check: # the
  shared checks`, inside the `jobs:` block, is read by every reader as
  the same line without its comment, and the comment is never read as a
  line of the job. `protect` computed the socle's checks under the job
  above such a line; `adopt` ran its `legs` job through one. Nothing else
  is read that was not: on 17 673 workflows without such a line, no
  answer and no rewrite differs. What a reader makes of a plain job line
  it now makes of a commented one, its misreadings included. `rehearse`
  keeps its own reader.
- **`migrate`, `cut` and `render` end in words on bytes that are not
  UTF-8.** `migrate` and `cut` read lists of names from git apart from
  the listing `check` makes, and ended on a decoding error where
  `core.quotePath` is off; they end on the refusal of the tracked names.
  `render` emptied its output and then failed on a value that is not
  UTF-8; it encodes first and writes nothing.
- **`protect --apply`, tried on a repository.** With 0.64.1, on a
  repository protected by a classic protection of five required checks:
  a run that sends nothing; a narrowing, one PATCH of the required
  checks; the widening back, one PATCH; a run that sends nothing. The
  protection read before and after is the same, the app bound to each
  check included: a PATCH of the same names kept every binding.
- **Impact.** [asks: nothing] [writes: protect, adopt] Nothing for a
  product to do. `protect` refuses where it wrote on a 404 that did not
  say the branch is unprotected, and where several rulesets each carry
  checks of the socle; `adopt` ends its `legs` job at a job line that
  carries a comment. No managed text and no workflow moves.

## 0.64.1 — 2026-10-11

Five corrections found by reading 0.64.0 again, each reproduced before it
was changed and read a second time by someone who had not written it. Two
are writes that did more than their plan said; the others are readings
that answered wrong.

- **`protect` puts the whole protection only where nothing protects the
  branch.** The whole protection, with the socle's shape, was put in three
  states where the plan said otherwise: over a protection that exists and
  requires no check, whose every setting it replaced under a plan that
  printed `keeps every other setting as it is`; beside a ruleset that
  requires none of the socle's checks, under a plan that said `never a
  classic protection beside it`; and on `main` where GitHub had not
  described the repository. It is now put only where there is neither a
  classic protection nor a ruleset. The first two states are refused, in
  the plan as under `--apply`, in the same words, exit 2, nothing
  written; the default branch is a reading nothing is written without;
  and a 200 that carries no protection is unread. On one scripted host
  and 142 312 runs, the whole protection was put 11 912 times before and
  112 after, each of those where nothing protects the branch. What GitHub
  answers to a change of required checks where none are required was
  not measured, so no write is guessed in place of the one refused.
- **`protect --apply` sends nothing for a protection that already holds
  what it would write.** It sent its write on every run, and a second run
  reported a write that had changed nothing. It compares the body with
  the reading, member by member, and never calls equal a member GitHub
  did not answer; equal, nothing is sent and the run ends on `protect:
  nothing to change`. A plan ends on those words only where `--apply`
  would send nothing and refuse nothing, and the plan of a ruleset never
  says them, since it does not read the ruleset. The result gains
  `writes` -- what `--apply` with the same flags would send --,
  `written` and `nothingToChange`.
- **A commit its repository has tagged is not said to carry no tag.**
  `dependencies` judged from the checkout, which holds the tags of the
  day it was cloned, so a pin moved to a release cut since then got the
  note at every run. A plan reads the checkout, asks nothing, and says
  that it did not ask. `--apply` asks the repository once, with ten
  seconds by the clock and nobody to prompt, brings the tags the commit
  carries, and says `carries no tag` only of a commit the repository
  answered for. `--apply` over a checkout already at its pin reached no
  repository before; it now waits that long at most for each pin it
  asks about. A plan that git itself made fetch, in the partial clone
  the socle makes, no longer does, with git 2.45 or later.
- **The gate of `cut` leaves the signing configuration to the signer.**
  It answered a clone that signs nothing with a `git config` line to
  copy, and a key the fleet does not name with `Add the key there`, where
  the texts the socle installs say those lines are the signer's own.
  Every refusal on `tag.gpgsign`, `gpg.format`, `user.signingkey`, the
  key and the allowed signers now says whose it is to change and gives
  no line to run; the address notes of `check` and `new` name the keys
  instead of printing `git config --global user.name NAME`. What is
  checked, the exit codes and the members of the result are unchanged.
- **A tracked name that is not UTF-8 ends `check` in words, and `adopt`
  writes nothing it cannot finish.** One such name ended `check`,
  `declarations`, `adopt`, `preflight` and `dependencies` on a decoding
  error; they end on a refusal that names the file, with nothing
  written, where the tracked files are listed. Reading through such a
  name is not done here: tried, it let `adopt --apply` empty
  `release.yml` and then fail. That write is closed where it was already
  open, with `[docs] named`: every managed file is encoded before the
  first is opened. Two readings beside it: a line that is not UTF-8
  next to a sibling's path was a false violation and is read; a document
  or a prose that is not UTF-8 ended the command or was skipped without
  a word, and is read with a note. Left as they were: `migrate` and
  `cut` on their own git answers, and the other files read strictly.
- **The self-test runs its classes side by side.** A thousand tests
  that each build a repository took nine minutes one after the other.
  `self-test` runs one test class per process, as many at a time as the
  machine has processors, or `--jobs N`; a class that fails is printed
  whole with the line that runs it alone. `--verbose` reports every
  test again: asked of the command alone, it had never been passed on.
- **The cost test of the privacy guard holds on a shared runner.** One of
  the socle's own tests bounded a reading by a clock: two mebibytes in under
  a second of processor time. The worst shape takes 0.57 s where the test
  was written, so a runner 1.8 times slower fails it, and one did, at
  1.04 s, on the merge commit of 0.64.0 -- the reading had not changed, and
  the same commit passed when its job was run again. The bound that says
  linear is the ratio between two sizes, and it stays as it was; the clock
  now stops at three seconds, which the two readings that took most of a
  minute still exceed.
- **Impact.** [asks: nothing] [writes: protect, dependencies]
  Nothing for a product to do. `protect --apply` writes less than it
  did and refuses two states it wrote over; `dependencies --apply` may
  ask a repository for its tags. No managed text and no workflow moves.
  A repository whose protection exists without required checks, or that
  a ruleset protects without any of the socle's checks, is now refused
  by `protect` where it was written to: that refusal replaces a write
  its plan denied.

## 0.64.0 — 2026-10-11

This version is what a product's first release cycle showed, in four
families; the bullets follow the ten changes as they were made, and the
last line says what a product has to do. Privacy before the push: the
address git makes up on a machine, what the tracked files and the history
say of the machine and the person behind them, and what a repository
still private does when a datum must leave it before it opens. Time lost
at a first cut: a `release` environment armed by hand, refusals of `cut`
that `check` could have said first, a pager that holds a finished command
through `ssh -t`, a checkout of the socle that did not know its version.
What a rehearsal proves, said by the rehearsal itself; and a third
party's commit that no tag carries, pinned on purpose, with every other
file that writes a pinned commit out again.

- **`check` notes an address git made up on the machine, before the
  push.** A clone with neither `user.name` nor `user.email` pushed twenty
  commits whose address carried the machine's name, long before any
  release. 0.63.3 stops `cut` on a release commit GitHub does not verify,
  which is correct and too late: one commit, at publication. `check` now
  notes, and refuses none of it: the identity git would write here, role by
  role and in git's own order — the environment, `author.email` or
  `committer.email`, `user.email`, `EMAIL` — when a role has no name or no
  address, or has an address of one of the two kinds below; the commits
  the branch has ahead of its upstream that carry one; the commits written
  under this checkout's address and another name than its own, which is
  what a history rewrite leaves when it reuses the identity of a merge
  commit — thirteen commits were redone for it; and the annotated tags
  whose tagger is such an address. No message prints the address it is
  about, which holds the machine's name: it names the rule that matched.
- **Two kinds of address.** One *made up on this machine* is the address
  git composes here — asked of git itself, with every configured identity
  taken away for the question, because the kernel's name for a machine is
  often not the one git resolves — or one with no domain. One *under a
  private name* has no dot in its domain, or ends in `.home`, `.lan`,
  `.local`, `.localdomain`, `.localhost`, `.internal`, `.intranet`,
  `.corp`, `.home.arpa`, `.fritz.box`, `.mshome.net` or git's `.(none)`:
  it may be a machine's, and it may be a real mailbox in a contributor's
  commit, so it is said and never refused. `.test`, `.invalid` and
  `.example` are in neither: they are reserved, and fixtures use them on
  purpose.
- **"Not pushed" is said of one range**, what the branch has ahead of its
  upstream. Without one — a new branch, an upstream deleted and pruned, a
  shallow single-branch clone, a push by URL, a pull request fetched from a
  fork — the note says what no remote-tracking ref of this clone reaches,
  and that it may or may not have been pushed.
- **One line that rewrites, and only where it was proved safe.** `git
  rebase COMMIT BRANCH --exec 'git commit --amend --no-edit
  --reset-author'` is printed only where all of this was read: HEAD is on
  a branch that has an upstream, the range is what it has ahead of it,
  none of it is a merge, every commit of it carries the address git
  composes on this machine as author and as committer, it starts from one
  commit, and the identity here is set. The message says what the line
  does: it checks the branch out, author and committer become the identity
  set here, author dates become now, signatures are dropped unless commit
  signing is configured, and it stops on an empty commit or a failing
  pre-commit hook. Everywhere else the note gives the count and the reason
  no line is given, and no command; the note about two names and the note
  about a private name never carry one.
- **Silent on a runner, and by another means than the branch note.** A
  runner has no identity and nothing to push, and a detached HEAD does not
  tell one here: a job started by a push checks its branch out by name,
  exactly like a clone made a minute ago. Where `CI` or `GITHUB_ACTIONS` is
  `true` or `1`, `check` reads nothing of this and says nothing; `false`
  and `0` are an author's machine.
- **Said where it is read in time.** Nobody runs `check` before a first
  push, and a note nobody reads prevents nothing. `new` and `adopt` say the
  identity note before a repository's first commits — `new` in its plan as
  in `--apply`, in a directory that is not a repository yet. And `adopt`
  proposes, in one line and never by writing it, an optional pre-push hook:
  `maelys-release hook DIR --apply`, the directory quoted, printed only
  where that line would write the hook — a repository, no `pre-push` yet,
  no `core.hooksPath`. It is not a managed file, and `check` reports
  nothing about it.
- **What the hook refuses.** It runs the new `maelys-release outgoing .
  --pre-push=REMOTE` with what git hands it, and each ref is judged for
  itself and for that remote: what it sends that neither the object the
  other side holds nor that remote's own remote-tracking refs reach.
  Another remote's refs take nothing off. A push that sends a commit, or an
  annotated tag, carrying an address made up on this machine is refused,
  with the ref and the remote named and no rewriting line; an address under
  a private name is said and passes; a push that sends none passes in
  silence, and `git push --no-verify` passes the hook once. **It fails
  open**: it does nothing where `maelys-release` is not installed, and
  where the command does not complete it says so on stderr in one line and
  lets the push through, so a check that did not run is never read as one
  that passed. `hook` never overwrites a `pre-push` the repository wrote,
  writes nothing where `core.hooksPath` is set, and says `nothing written`
  whenever it wrote nothing. `outgoing DIR` alone reads `HEAD` and exits 2
  only for what a branch has ahead of its upstream; a directory that is no
  repository is a failure, not a count of zero; and it is not silent on a
  runner. Neither command needs a product name. `docs/cli.md` and
  `docs/cli-contract.json` carry the two commands.
- **What every reading now asks the host.** The identity keys of git's
  configuration, the branch and its upstream, the commits ahead of it, the
  tags, and what git would compose here; for `adopt`, `core.hooksPath` and
  where git reads this repository's `pre-push`. All of it goes through the
  host boundary and is in the API reference, which records an account and
  a machine that do not exist: the recorder answers that one question
  itself and never asks the real machine.
- **Not done here:** `preflight` still does not refuse an unset
  `user.email`, and the managed blocks say nothing of the identity: a
  managed text is a minor version and an adoption for the fleet, which a
  note does not ask. A range that is not provably this machine's own gets
  no line and no other help: rewriting it is the author's, with the count
  the note gives. Nothing says whether an annotated tag was pushed, so
  `check` notes every one that carries the address.
- **`check` reads what the tracked files say of the machine and the person
  behind them.** A file can carry the name of the machine it was written
  on, a home directory, an identifier of an installation or of an account,
  and nothing in the socle read a tracked file from that angle. Six
  families now are, each by the shape of a value: this machine's own name,
  a home-network host (`NAME.home`, `NAME.lan`, `NAME.local`,
  `NAME.home.arpa`), a personal path, a UUID or a long identifier under an
  identity key, an e-mail address the repository does not publish itself,
  and the terms of a list the author keeps outside every repository.

  By shape and not by substring: a sieve on `.home`, run over a clean
  product, reported three lines that were all field accesses in code, and
  none of them is reported now. A file is a document by its name: JSON and
  JSONL are parsed, and a body held as a string is parsed in turn; YAML,
  TOML and their like are read a line at a time; in any other text only the
  shapes that cannot be code are looked for. A file named as JSON that
  does not parse is read by its lines and listed as such. What is out of
  scope is a list in the conventions: a Markdown code block, XML, CSV, a
  constant in a source file, a document under another name.

  An identity key has one definition, which git, the search before a parse
  and the rule all read: one of `installation`, `device`, `machine`,
  `account`, `user`, `organization`, up to three separators, `id` or `ids`
  — `installationId`, `User ID`, `user.id`, `accountIds` — and `id` in an
  object named for one of the six.
- **No output shows what a family matched.** A check that copies what it
  found into a CI log publishes it a second time. A finding leaves without
  its value. A key and the name of a file are values too: each is examined
  by every family, a match is a finding of its own, and it is shown by its
  position — `tracked path 17, fixtures/(not shown)/b.json`. Before
  anything leaves, every line and every string of the data is compared
  with every value found. A line of `[privacy]` the grammar refuses is
  named by its number and never quoted.
- **What was not read is said**, in the line that says what was: archives,
  images and documents with metadata, binary files, files above 4 MiB,
  submodules; a file read in part because it held more than a hundred
  findings of one family. An invented identifier is not a finding, by a
  rule whose figures are in the conventions for every length it accepts.
- **A note, until the repository raises it.** No product that was green
  turns red. A repository that is clean declares `[privacy]` in
  `maelys-release.conf`: `refuse`, alone or with the families it raises;
  `fabricated NAME…` for the names it invents for fixtures; `except PATH
  family FAMILY REASON`, with `key KEY` when it names one, for what stays.
  A line of the section that is none of these is a violation in every
  repository, whatever publishes it: a refusal that was mistyped is never
  a silent note. An exception excuses one family under one path — a file,
  a directory with its `/`, or a `*` that stays inside one component — and
  nothing beside it. It designates and never says what it excuses: the
  guard compares what it found with the declaration file and reports the
  line that holds it. No form takes a fingerprint of the value, and the
  conventions say what the grammar refuses by shape and what no parser can.
- **What only the author's machine knows is read there.** The machine's
  name comes from `hostname -s` and, on macOS, `scutil`; the author's own
  terms from `${XDG_CONFIG_HOME:-~/.config}/maelys-release/private-terms`,
  one a line, since a committed list of what must not be published would
  be the publication. Neither is looked for on a CI runner, which has a
  name and no author, and neither counts towards a refusal there. Neither
  is ever an argument of a process: git reads them on its standard input.
- **`check DIR --history` reads every ref**: its name, every name a tree of
  the history gave a file, each blob once and each blob counted, every
  commit message, every author, committer and tagger line. Nothing in a
  history refuses — a published tag is never rewritten — and it says what
  it did not read: the pull request heads GitHub keeps and an ordinary
  clone does not bring, a shallow clone, the objects it left unread or a
  partial clone never fetched, a name that is not UTF-8, a listing git
  refused.
- **`preflight` says when a public repository has secret scanning or push
  protection off.** The guard reads no secret: a token has a format, and
  the service that sees every push is GitHub's. A note, read from the
  repository document `preflight` already had, so it costs no call; a
  reader who does not administer the repository is not shown the setting,
  and is told nothing.
- **What it costs.** git names the files that hold a shape, in two calls
  that read each file once, and only those are opened; a file is searched
  before it is parsed; the reading is linear in what it reads.
  Measured on a busy laptop: a file of 4 MiB built to be slow, in any of
  thirteen shapes, under a second of processor time; a tree of 50 000
  small files that hold nothing, 3 to 7 s according to what else the
  machine was doing, where opening each file here took 55; this
  repository's `check`, from 1.8 s to 2.2 s.
- **Both references are re-recorded**, twice on this branch. `check` and
  `preflight` ask the host whether `hostname` and `scutil` exist, and git
  for the tracked files and for those that hold a shape. The recorder
  answers that neither tool exists: a reference is replayed on every
  machine and belongs to none, so the name of the machine that records it
  is never asked for. Both references had already moved on main since
  0.63.0 without a recording — a managed script, an option of
  `dependencies`, a line of `protect` — and the commits that record them
  tell what was already there from what this change adds.
- **Not done here.** `cut` does not run the guard on the commit it
  releases; the managed texts do not mention it; a product that pins an
  older socle is checked by that socle, and `--history` there needs
  `MAELYS_RELEASE_NO_RELOCATE=1` until its pin has moved. A binary file
  whose name does not say it is one is searched as bytes and counted as
  unread only where a shape was found. And the guard reads shapes: what
  the conventions list as out of scope is not found.
- **A third party's commit that no tag carries is pinned on purpose, and
  held to its branch.** Asked for a product to come, which builds a
  third-party library at a commit of its main branch that no tag carries:
  the part it uses is newer than any published version. A pin may now say
  `unreleased <branch>`, a fourth attribute beside `repository`,
  `submodules` and `on-request`: the commit of line 2 is on that branch,
  under no tag, on purpose, and line 1 is the last tag before it. The word
  is the reason and the branch is what can be verified — a tag holds its
  commit for good, a branch until somebody rewrites it. Third party only:
  the line is refused without a `repository` line, and with one that names
  `maelys-dev`. A Maelys repository is pinned on a tag, and that rule does
  not move.

  What is verified depends on who holds what, and each place says where
  its reading stops.

  `check` and `declarations` read the pin file and hold no clone. They
  verify **the grammar and the string of the URL, and nothing else**: a
  Maelys pin trying the line, a branch or a line 1 that git would not take
  as a name — `HEAD`, `refs/heads/main`, `v1.1.0^0` — `git describe`
  output on line 1. `check` says in one `ok` line that it read the pin
  alone.

  `dependencies DIR` reads the checkout it made, offline, when that
  checkout is at the pin: line 1 is exactly a tag, an ancestor of the
  commit and not the commit itself. Any ancestor tag is accepted, and one
  that is not the last is a note naming the nearer — a third party that
  tags an older commit of its branch must not turn a product red. A tag
  the checkout does not hold is a note, since it may have been made since.

  `dependencies DIR --apply` asks the repository: one fetch of the one
  branch, and of the one tag when the checkout lacks it. A branch that is
  gone, a branch that no longer holds the commit, a line 1 that is no tag
  of the repository: a refusal naming the pin. Measured before the rule
  was written: a checkout refreshed onto a newer commit keeps the
  branch's ref of its clone, and answers "not an ancestor" for a pin that
  is right. So nothing is refused on the branch without asking, and every
  row of a plan says that it did not ask. A pin that is also `on-request`
  is neither fetched nor judged without `--all`.

  "No" is kept apart from "cannot know": a repository that does not
  answer, a shallow checkout, a checkout cloned without its tags are
  notes, "not verified", where each read as a refusal. And a refusal says
  what was read: a branch that dropped the commit is named with its tip,
  and nothing claims the repository still serves the commit unless this
  run just obtained it. The day it does not, on a new machine, the failure
  names the pin and its branch, and gives its reading as a reading beside
  git's own words, where git's words alone were all there was.

  `declarations` returns these pins under `unreleased`, with the
  repository, the branch, the tag and the commit of each; a pin refused
  for any of its lines is not among them. `cut` holds them to the rule of
  every pin, the entry names the dependency it re-pins — a rule that had
  no test through `cut` itself, and passed the suite with its call taken
  out; it has one.

  **What this does not do, stated plainly.** No workflow runs
  `dependencies`, and `scripts/checkout-dependency.sh` reads nothing of
  the branch: nothing in CI or in a release checks that line 1 is an
  ancestor, that the branch holds the commit, or that the branch was not
  rewritten or deleted. CI learns of it the day the clone fails, unless
  somebody ran `dependencies DIR --apply` first. And `check` re-executes
  the socle a product pins: a product on an older socle gets no refusal at
  all for the line, grammar included, until it adopts. An untagged commit
  can still disappear at the third party; the conventions recommend a
  mirror the product controls, where a tag of the mirror's own holds the
  commit — an ordinary pin on a tag, then, with no `unreleased` line — and
  say what it costs.

  Tried on a public third-party repository before anything was claimed,
  and again after the review: a small C library, pinned nine commits past
  its last tag on its default branch and under no tag. The managed scripts
  clone it; `check` answers 0 with one `ok` line and the notes it had
  without the pin; `declarations` names it under `unreleased`; a plan says
  on its row that nothing was asked; `dependencies --apply` asks its host
  and has nothing to say. Each rule was then broken on that pin. The line
  without `repository`, a `maelys-dev` URL, that URL with a port, a space
  after the URL, another case, a tab, `HEAD` for a branch, `v1.1.0^0` on
  line 1: `check` exit 2, each named. A line 1 that is not an ancestor, a
  line 1 that is no tag of the repository, a branch that does not hold the
  commit, a branch that does not exist: `dependencies --apply` exit 2,
  naming the pin — and `check` exit 0 on all four, since it has no clone
  to read. And on maelys-http, which pins Mbed TLS twice, on tags: `check`
  returns the 24 lines it returned, its plan gains the two managed files
  below, the script as `mechanism` and the skill as `prose`,
  `dependencies --apply --all` materialises its three pins and says
  nothing, and the new script clones its pins as the old one did.
- **A pin has one reading, and it is the managed script's.** Found by a
  review of the line above, and wider than it. The script matches an
  attribute from the first column of a line to the last, takes the first
  `repository` line, and falls back to the organisation when it matches
  none; the socle's reader stripped each line first and took the last.
  Measured on the script: `repository <URL>` followed by one space is a
  third party for `check` and no line at all for the script, which clones
  the fleet's repository of that name. The reader now refuses what the
  script would read differently or not read: a carriage return, a line 2
  that is not the commit alone, a space or a leading dash on line 1, an
  attribute line with a space around it, a tab, two spaces, another case,
  a colon, an attribute given twice. A line that starts with no word the
  socle knows is a note and not a refusal, as a section of the declaration
  file is: a product pins the socle by commit, and the next attribute must
  not refuse it before it adopts.

  **And the script refuses that line itself: `scripts/checkout-dependency.sh`
  changes behaviour, for a malformed `repository` line and for nothing
  else.** The reader in Python does not close this alone — `check`
  re-executes the socle a product pins, so a product on an older one is
  told nothing while its jobs run the script it carries — and cloning
  another repository than the one the file names is the worst outcome a
  clone script has. A line that starts like a repository line and is not
  one its reader matches — a space after the URL, a space or a tab before
  the word, a tab for the space, another case, a colon, no URL — stops the
  script with exit 65, naming the pin file and the line, before anything
  is cloned; a second `repository` line does too. A well-formed pin is
  cloned as it was: a third party's, a plain pin of the fleet, and one
  carrying `submodules`, `on-request` and `unreleased` together are held
  by tests that run the script against served repositories, under `sh` and
  `dash`, and the refusals were tried under dash with mawk and under
  busybox as well. The script refuses nothing else: what it does not read,
  it ignores, as before.

  A `repository` URL takes one shape, `https://host/owner/name` with
  `.git` or without: no user, no port, no empty or dot segment, no
  percent-encoding, no dot after the host. Each of those read as "not
  maelys-dev" and reached it. What a string cannot decide is said in the
  conventions and not implied away: a fork under another owner, a
  repository renamed or transferred, a host that serves the fleet's
  repositories under another name.

  Measured before any of it became a refusal, on the 62 pins of the 17
  repositories of the organisation that carry any: no pin has a problem
  under the strict reading, none holds an unknown line, and each reads as
  it did. And line 1 reaches git as a revision and never as an
  option: it went to `git rev-list` bare, where `--all` on line 1 answered
  with a commit.
- **Line 1 of a pin says what the socle accepts.** The script's header, the
  skill, the README, the conventions and the reader's own comment said
  "the nearest tag, for humans". `dependencies` refuses exactly that pin
  whenever the commit carries no tag: its nearest tag names another commit,
  "one of the two is wrong". And since 0.63.2 `migrate` writes a third
  thing. The conventions now give line 1 in each case the code accepts, in
  one table: the tag the commit carries; past a tag, what `git describe
  --tags` says of it, as `migrate` writes; under `unreleased`, the last tag
  before it. A third party's pin refused or noted for its line 1 is told of
  the line; a third party's untagged commit under `git describe` output,
  which passed without a word, gets the note the incident it comes from
  asked for. And a line 1 that names nothing over a commit that does carry
  a tag, which passed in silence for every pin, is a note that says what
  the checkout holds. The other words a Maelys pin reads are the ones they
  were.
- **`protect` writes the release environment.** The first release of a
  product was refused three things, and the third was two `gh api` calls
  copied by hand from the conventions to arm its `release` environment.
  The second was run twice, which cost a reading of the list to know it
  held one rule and not two, and both were run again when the repository
  was created anew. For a product the socle releases, `protect DIR` now
  plans the environment beside the checks the branch requires — what it
  admits today, what it would admit, and each call `--apply` would send,
  body included — and `--apply` arms it: a custom deployment policy and
  exactly one rule, tag `v*`. It reads through the reader `preflight`
  verifies with, so the two commands cannot describe two environments. A
  repository that publishes its own way is neither read nor written, and
  neither is anything under `--without-legs`, which is the narrowing half
  of a rename and nothing else.
- **Two halves, and neither waits for the other.** The protection and the
  environment each have their reads, their refusals, their writes and
  their read-back. A half that will not write says so in the result —
  `REFUSED` in the text, `refused` in the JSON — and the other still does
  its work, so a repository whose protection this command cannot write (a
  ruleset of the organisation, a renamed check that has not run) still
  gets its environment. When a write of either half is refused by GitHub
  or does not read back, the other half still runs, and the error says
  what each had written and what each replaced: the `before` record of a
  protection was promised to the terminal of every run that wrote, and an
  error after the write did not print it.
- **One rule for the exit code, and a refusal is no longer an error.** 2
  when something stands that `--apply` does not settle or when `--apply`
  refused a half; 0 otherwise, a plan whose writes `--apply` would make
  included; 1 when the command could not run, or a write failed or did
  not read back. `protect --apply` refusing — a check it would stop
  requiring, a name no merged pull request has produced, a reading GitHub
  did not give — used to exit 1 with `PRECONDITION_FAILED`; it exits 2
  with `refused` in its data. The withdrawal check stays an error.
- **Nothing the environment carries is erased.** GitHub's reference says
  what `PUT environments/NAME` sets and not what it leaves of a member it
  omits, so nothing relies on an omission. An environment whose policy is
  already custom is never `PUT`: its missing rule is one `POST`. One that
  exists without a custom policy is `PUT` with what was read of it —
  reviewers by type and id, `prevent_self_review`, the wait timer,
  `can_admins_bypass` when it reads false — and what cannot be sent back
  as read is a refusal: a reviewer without an id, a reviewers rule that
  names nobody, a rule of an unknown type. An environment is created only
  when its own read answers 404 *and* the list of the repository's
  environments, read whole, does not name it, both asked again at the
  moment of creating; an answer that is not an object is unreadable, not
  an absence.
- **The list is read whatever the policy, and again before the rule.**
  Policies GitHub kept from an earlier custom policy would become the only
  rule the moment the policy is custom — a branch admitted and no tag.
  Measured twice. On an environment of the fleet with no deployment policy
  the listing answers 404. On the pilot's, set from a custom policy back
  to no restriction, it answered 404 as well, and once the policy was
  custom again the rule it had held was gone: nothing kept, on that one
  measurement, which does not make the reading after the `PUT` less
  necessary. Where GitHub does give the list, anything but the tag rule is
  a refusal before any write, and where it does not, the list is read
  right after the `PUT`, and if it holds anything else the policy is put
  back as it was read and the half is refused. The list is read again
  immediately before the rule is posted, on every path, and every write is
  read back: the policy that was sent, the tag rule and no other policy,
  and every protection where it was — the reviewers compared as a set of
  type and id, whatever their order. **What remains:** a change somebody
  else makes between the last read and a write is not prevented; it is
  detected by the read-back and said.
- **A limit to protected branches is called a limit.** `preflight` said of
  an environment that admits protected branches only that it "has no
  deployment policy: any branch … can publish", which is false of it. It
  says what the limit is and that a tag cannot deploy, and `protect` says
  that its `PUT` replaces that limit by tags `v*` rather than adding to it.
- **The reviewer is not the socle's to choose, and the line that names one
  erases nothing.** `[gate] reviewer` on an environment that requires
  nobody is the line `preflight`, `cut` and `protect` print, with exit 2:
  `protect` creates the environment and its rule, and names nobody. That
  line was a `PUT` of the reviewer alone; on the reading where a `PUT`
  leaves nothing of what it omits, it erased the deployment policy, the
  wait timer and a disabled bypass. It now points at the settings page
  and, where everything the environment holds can be carried, gives one
  `PUT` built from the reading of that moment that carries all of it,
  with `ID` to replace by the reviewer's numeric id and the command that
  prints it. Where something cannot be carried, no command is printed.
- **`preflight` names the command, on the directory it was given.** A
  missing environment, and one that is not limited to tags, are answered
  with `maelys-release protect DIR --apply` where the first said "create
  it". Since the halves are independent, that remedy holds for a
  repository whose protection `protect` refuses to write.
- **Tried on the pilot on 2026-10-11, and what is still unproven.** The
  writes were first proven against a host that answers as badly as the
  reference allows — a `PUT` that replaces the whole environment, a `POST`
  that never refuses a duplicate, a kept list that shows only once the
  policy is custom — and then sent to GitHub, from this change's own code,
  on the `release` environment of the pilot. As it stood, limited to tags
  `v*` with its reviewer: the plan said nothing to change, `--apply` wrote
  nothing to the environment, its reading before and after was byte for
  byte the same, and a second run said the same; the protection half added
  one required check and read it back. Then the environment was set by
  hand to no restriction, its reviewer kept. The plan announced a `PUT`
  carrying the policy, the reviewer as read, by type and id, and
  `prevent_self_review: false`, then a `POST` of the tag rule. After
  `--apply` the environment read with a custom policy, exactly one rule —
  `v*`, of type tag, under a new rule id — its reviewer, the same,
  `prevent_self_review` false and `can_admins_bypass` true. A second run
  said nothing to change on an identical reading, and `preflight`, run by
  the socle the pilot pins, said ready to tag. Still unproven, the pilot
  having none of them: `can_admins_bypass` false and a wait timer
  surviving a `PUT` — the first is sent on the strength of what GitHub
  returns, not of its documentation, whose page for this endpoint does not
  list it —, a reviewer of type Team, the creation of an environment that
  does not exist, and the write that puts a policy back. Custom deployment
  protection rules (GitHub Apps) live on another endpoint and are neither
  read, sent nor compared. The plan had been run read-only the day before
  against the pilot and one product declaring `[gate] none`, and said
  nothing to change on both; the reference replays it on two more from
  recorded answers.
- **What a second run does.** It writes nothing to the environment and
  says `environment: nothing to change`. The protection half is not
  silent in the same way, and is unchanged: `--apply` sends the required
  checks again even when nothing differs, reads them back and says
  `protect: applied`.
- **`check` says beforehand two of the things `cut` will refuse.** Twice in
  two days a new product was handed over with the entry of its release
  left undated, once with `VERSION` already moved to the version to cut.
  `check` had answered "conventions: ok" to whoever prepared it, and `cut`
  refused in front of whoever signs: right, and at the wrong moment.
  Measured before changing anything: an entry `## X.Y.Z — (undated)` above
  a `VERSION` left alone passes `check` and is refused by `cut` as "no
  dated entry"; a `VERSION` moved by hand with its entry dated passes
  `check` and is refused as not coming after the current version. Only the
  two together were already a violation. `check` now notes both, in
  `cut`'s words, and refuses neither.

  **An entry `cut` will not read.** `cut` reads the title `## X.Y.Z` and a
  date on that line. An entry of a version after `VERSION` without a date
  is noted, and so is one titled `## [X.Y.Z]`, `## vX.Y.Z`, `### X.Y.Z` or
  with a second space, dated or not: three products title theirs with
  brackets, and `cut` answers "no dated entry" to each. Whether an entry
  is found is asked of `cut`'s own reader. A fenced block is skipped. And
  one rule for the date, in the note as in the managed texts: a release is
  handed over with its entry dated that day, never a later one, which
  `cut` refuses too; until then its changes sit under `## Unreleased`.

  **A `VERSION` no tag has published, on an author's checkout.** Where `CI`
  or `GITHUB_ACTIONS` is set, `check` says nothing of it and asks git
  nothing for it: the shared CI checks out the whole history and runs
  `check` on the release commit itself, where `VERSION` is by construction
  a version no tag carries yet. Elsewhere it is told to nobody it is
  normal for — `0.0.0`, a version tagged as candidates `vX.Y.Z-…`, and a
  release in progress, recognised by what a release leaves whatever the
  merge: a branch `release/vX.Y.Z` or `release/X.Y.Z` here or on `origin`,
  the subject `cut` writes (`<product> X.Y.Z`, with ` (#N)` after a
  squash), or the subject GitHub gives the merge of that branch — nor to a
  checkout that cannot know: not a repository, shallow, cloned with
  `--no-tags`. Measured on eight products at their last release commit,
  the tag deleted: seven are told nothing. The eighth moved `VERSION` in
  the pull request of a feature and tagged eleven commits later, which
  nothing separates from a version moved before `cut`; so the note says
  what is observed, then the two states that read the same — a release
  waiting for its tag, where nothing is to be changed, and a version moved
  before `cut`, to set back — and what each asks, in that order. The
  version to go back to is the one this history reaches, not the highest
  tag of the repository, and the note says to fetch the tags first: `git
  pull origin main` brings none. A repository that publishes by its own
  means sets `VERSION` by hand, as its seeded `RELEASING.md` says, and
  runs `check` in exactly that state: it is told the state and no revert.
  `preflight` does not carry the notes: it reads `VERSION` as the tag to
  come. A repository whose mechanism is `none` reads none.
- **`0.0.0` owes no changelog entry.** `check` asked for a dated entry of
  `VERSION` whatever it held, `adopt` refused without it, and `0.0.0` says
  nothing was published. `new` could answer in the right place, first; a
  repository adopted with a history of its own wrote the entry by hand
  when asked, above its first release, and has read upside down since.
  The entry is no longer asked of anyone; `new` still writes it, where
  every release lands above it. A `## 0.0.0` standing above the entry of
  another version is a note naming the two remedies — delete it, or move
  it to the end. The order of versions in general is not judged: a
  maintenance release is written after a later minor.
- **The managed texts say the state a release is cut from, each for the
  repositories that receive it.** The block of a product the socle
  releases says `VERSION` waits for `cut`; the block of a repository with
  its own mechanism says it moves in the pull request that prepares the
  tag when the release is made by hand, as the `RELEASING.md` seeded
  beside it describes, and by `cut` when it is made with `cut`. Both, and
  the skill, give the rule for the date, and say what `cut DIR X.Y.Z`
  without `--apply` is: a reading of the release as `cut` will read it,
  which changes no file of the product and nothing on GitHub, and needs
  `gh`, the network and a `main` level with `origin`. What it says of the
  version, the entry and the worktree is about what was prepared; its
  lines on `tag.gpgsign`, `user.signingkey` and the signing key are the
  signer's own, exit 2 on those alone is expected of anyone else, and no
  key is ever configured to turn them green. It does not run what only
  `--apply` runs.
- **What `check` does not foretell** is listed in `docs/conventions.md`,
  with every refusal of the first stop and who reads it: `check: ok` is
  not "`cut` will pass". Among them an entry dated in the future — `check`
  would answer differently from one day to the next on the same tree —
  and a pin moved since the last tag that the entry does not name, which
  costs two more readings of git on an entry `check` cannot choose.
- **The block says what to pass through `ssh -t`.** `protect --apply`, run
  that way, wrote and then opened the pager on the account of its write:
  the screen stopped on `:`, and a command that had finished looked hung.
  The contract pages text on a terminal and makes no difference between a
  plan and a write that is done, so nothing is changed in the vendored
  framework; both forms of the block now say to pass `--pager never`
  there. It can stop and does not always: with `PAGER` unset the
  framework runs `less` with `LESS=FRX`, which returns by itself when the
  account fits the screen, so only a longer account waits — or any one on
  a host that presets `PAGER` or `LESS`. Reproduced without a network, on
  a pseudo-terminal: `adopt --apply` writes, then starts the pager; with
  the option it prints. The skill does not repeat it: the block is in
  every repository that carries the skill.
  What this asks of the framework and its contract — that a command which
  has just written does not page its account — is theirs to decide, and
  is not done here.
- **The socle a product fetches by commit knows which version it is.**
  `scripts/checkout-dependencies.sh` fetches the socle at the commit of the
  `uses:` line, with `fetch --depth 1`, and no tag comes with a commit. So
  `cut` run from that checkout noted "socle untagged" at every release, and
  `adopt` refused it without `--allow-untagged` — for a commit the same
  line names `# vX.Y.Z`. The script now brings that tag by name, as a
  label and nothing more. The commit on the line decides what is checked
  out, alone and first. A comment that is not `vX.Y.Z` and nothing else
  asks the remote nothing and is never handed to git: `# untagged`, which
  a candidate under trial writes, or what `git describe` says past a tag.
  The remote is asked what `refs/tags/vX.Y.Z` names before anything of it
  is fetched, and a tag that names another commit is not fetched at all.
  The tag is created only when what was fetched resolves, peeled, to the
  pinned commit and, for a tag object, calls itself by the name asked for.
  Whatever is declined is said on stderr and fails nothing. Stdout is the
  two assignments it was: it lands in `$GITHUB_ENV` whole.

  Three things a review of the first form of this found, each reproduced
  before it was closed. A tag object named `v99.0.0` served as
  `refs/tags/v9.9.9` on the pinned commit passed the commit test, and the
  checkout described itself as `v99.0.0`: `git describe` reads the name
  inside the object. The script fetched a tag that named another commit
  before declining it. And a tag naming a tree left git's own `error:`
  under the script's sentence. The remote is now asked by the whole name
  of the ref, so a branch named like the tag is not the tag.

  The two calls that ask for the tag give up on a remote that accepts and
  then says nothing, through git's low-speed settings — 1000 bytes a
  second over ten seconds, no `timeout` command. Measured against a server
  that accepts and never answers: cut after that time with "Operation too
  slow". **Not bounded, as before this change:** the fetch by commit above
  them, and the clone of every pin. A remote that hangs there holds the
  job.

  Tried on a scratch clone of the pilot product, its workflows pinning
  v0.63.3: the fetched socle answers `v0.63.3` to `git describe --tags
  --exact-match`, where the script of 0.63.3 leaves it without an answer.
  One question and one fetch more per job, of one tag object. Run under
  the `sh` of macOS and under dash; not run under busybox.

  **Where "untagged" is still read after this.** Only the checkout this
  script makes carries the tag. The socle is fetched by commit in five
  other places, and none was touched: the four steps of
  `check-product.yml` and `check-legs.yml` that clone it on a runner, and
  the cache from which `check`, `preflight` and `rehearse` run the pinned
  socle. `cut` or `adopt` run from one of those still says "untagged".
- **A rehearsal says which step it replayed, and what it did not.** Two
  products rehearsed their packaging on both Linux architectures, read the
  green as "CI will be green", and had their pull request stopped by the
  check legs of the shared CI, in the same cycle (#194). Measured before
  anything changed. Their packaging exports `CC=clang`; the legs name no
  compiler and build with the runner's `cc`, gcc. In the rehearsal image,
  gcc 15.2.0 refuses `(void)read(...)` under `-O2 -Wall -Werror` and clang
  21.1.8 accepts it; a `realpath` into a sized buffer imports
  `__realpath_chk` with gcc and `realpath` with clang. Both are the
  fortification level and not the libc: Ubuntu's gcc defines
  `_FORTIFY_SOURCE=3` by itself when it optimises, its clang does not, and
  clang given the macro imports the same symbol. And `rehearse --check`
  already stopped the first, with gcc, as the leg does — so the compiler of
  `--check` was never the defect. A package rehearsal built with the
  compiler its script chose, said `built`, and said nothing of what it had
  not run.

  The result now carries `replayed`, `notReplayedSteps` and `notReplayed`:
  the one **step** a rehearsal replayed, the other steps of that job, and
  the jobs of the shared CI, under the names a pull request shows. A step
  and not a job, because the job does more: the build job of the release
  verifies before it packages when a product carries a verify script,
  attests, and on a target `[package]` leaves out never packages at all —
  a package rehearsed there replays no step, and says so; the `linux` leg
  ends on the socle's drift check. A line given by hand names no step,
  for `--package-command` as for `--check-command`. The text says all of
  it, with the command that replays the leg; the log names the image's
  `cc`.
- **`rehearse --check` is the check step of the leg, as far as a container
  goes, and for any product that calls the shared CI.** It ran `make check`
  whatever the product's CI runs, and it refused a product the socle does
  not release although the leg is not the release mechanism. Three products
  pass a `check_command` of their own: for maelys-http and maelys-oci
  `rehearse --check` now runs that line where it ran `make check`; the
  third publishes by its own means and was refused, and is now rehearsed.
  The package mode keeps its requirement.

  **The line is read for certain, or nothing runs.** The socle reads
  `ci.yml` by its lines, so it reads the shapes it reads exactly — a plain
  or quoted value on its line, a literal block, a folded block — and
  refuses every other, and any empty line, before anything is written or
  started, naming the line of `ci.yml` and `--check-command` as the way
  out. An empty line passes `bash -e`: a reader that guessed was green for
  having run nothing. "The default of `check-product.yml`" is said only
  when the call was read and passes none. A check is no longer given
  `dist/`, and a package creates it after the last refusal.

  **Made equal to the leg:** `clang` beside `build-essential`, installed
  with their recommended packages; the line in a file under `bash
  --noprofile --norc -eo pipefail`, with `CI=true`, `LANG=C.UTF-8` and none
  of the rehearsal's variables — `TARGET` was in the environment of `make
  check`, where a Makefile's `TARGET ?=` reads it; an `apt-get update` that
  fails is a warning; the step is bounded at the job's 30 minutes. **Not
  equal, and said in every result** as `unlikeTheRunner`: root, the tools
  the runner image carries and the container does not, the merge commit, the
  versions of the day. A check that stops on a command the container does
  not have exits 127 on it by name and says where a product declares such a
  tool; a product whose Makefile calls `cmake` or `pkg-config` without
  declaring it will read that, where its CI is green.

  `--check-command` no longer declares a default in the catalog, and
  `docs/cli.md` and `docs/cli-contract.json` are regenerated.
- **Not done, and said in the result:** the sanitizers and fuzz jobs are
  not replayed — clang is what both products had rehearsed with, and those
  jobs run on x86_64, the emulated architecture of the machines the fleet
  develops on. The value of `DEBIAN_FRONTEND` on the runner is not
  measured; the step runs without it. And the third finding was coverage,
  not compiler: a conformance kit skipped its zsh and fish checks in the
  rehearsal — as it does on the Linux legs, whose image carries neither
  shell. The rehearsal hid nothing; a product that wants those checks run
  declares both under `[linux]` of `dependencies/packages`, as maelys-cli
  does. `docs/conventions.md`, "What a rehearsal replays, and what it does
  not".
- **`check` names every file that writes a pinned commit out again.** In an
  orchestrating product the commit of one dependency lived in three places:
  its `dependencies/<name>.pin`, a table in a bootstrap script, and a
  document. Moving it took three edits, verified by hand. `dependencies`
  already notes what a product pins at another commit than its own
  dependencies do; `check` now notes a pin whose commit is written in
  another tracked file of the product itself, with the files and the
  lines, so that the places are one known list: `dependencies/NAME.pin:
  the commit it pins (abc1234) is also written in 2 other tracked files:
  docs/build.md:4,5, scripts/bootstrap.sh:12`. A path that is not an
  ordinary name is quoted, as JSON, so the list can be cut again.

  The forty characters and nothing shorter. Three kinds of file are left
  out: another `dependencies/*.pin`, a `CHANGELOG.md` — it says what a
  version pinned, and is not rewritten — and, under `docs/`, what is not
  prose, which the conventions already call data. Prose there is read in
  every form the socle calls prose, `.md`, `.markdown`, `.txt` and `.rst`:
  the first form of this exempted the last two as data.

  **Lock files are not exempt by name; the note is worded so that it
  claims no edit by hand.** It says the files are there and that each, when
  the pin moves, "is edited, written again by its tool, or left as the
  record it is". The fleet tracks eleven lock files and none names a pin's
  commit.

  **What it notes that nobody will edit.** Measured on a shallow clone of
  every repository of the fleet, before deciding and again after the
  corrections below, with the same counts: 53 pins in the 15 repositories
  `check` answers for. A changelog names a pinned commit on three lines
  and seven data files under `docs/` do, all left out; no lock file, no
  generated reference and nothing of the documentation repository does.
  The rule notes 10 pins in 5 repositories, 38 repetitions in 23 files:
  seven files of code, a workflow or a formula template, nine of prose,
  and seven that are records of a past state by their own path — fifteen
  repetitions, all in one repository, where five pins are each written in
  four to seven files. Those seven are named and will not follow the pin.
  They cannot be told from a document that must; no note names records
  alone; and they leave the list when the pin moves.

  Three defects a review found in the first form, each reproduced before
  it was closed. A tracked line that is not UTF-8, beside the commit,
  ended `check` on a decoding error — exit 1, no envelope — for a rule
  whose promise is to change no verdict. A lone carriage return, a form
  feed or U+2028 before the commit cut the line in two and the copy was
  not named. And under `color.ui=always` the note vanished without a word.
  `check` now asks git for the match alone, never the line, with quoted
  paths: what it reads back is ASCII whatever a file contains or is
  called. And what a user's configuration may change in that search —
  colour, a column, full names, the fallback outside a repository,
  recursion into submodules, unquoted paths — is set back on the command.

  One `git grep` for all the pins of a product, between 41 and 86 ms on
  those clones under load, and none for a product that pins nothing. A note, never a
  refusal, in `check` alone.

  Not done: no field of `check --format json` carries the list as data —
  it is in the message — and the socle's own commit on a `uses:` line is
  not a pin and is not searched. Not proved here: a file whose *name* is
  not UTF-8, which the file system this was written on refuses to create;
  what git prints for one is read back in a test, the file itself is not.
- **What a repository still private does when it must lose a datum before
  it opens.** The conventions say a published tag never moves; they did not
  say what precedes publication. A private repository went through it, and
  `docs/conventions.md` now states it, the limit first: only while nobody
  else consumes the repository. A `push --force` is not enough — the
  protection `protect` writes refuses it, and GitHub keeps
  `refs/pull/N/head`, which a plain clone never shows — so the repository
  is deleted and recreated, its environment and protection set again, its
  versions cut again, and the pinned commit changed at every consumer.
  Deleting asks the token for `delete_repo`, which a login does not grant.
  Clones and branches left on the old history are deleted or reattached
  with `rebase --onto`, never merged: measured, a plain merge brings the
  datum back without a word. A formula quoting the old archive follows.

  Measured for this page: the pull request heads of a public repository
  against a plain clone of it (27 on the remote, none in the clone, 7
  naming a commit no branch reaches), the merge and the rebase on a local
  history, the hashes and the archives after a rewrite. Read, not
  exercised: the scope, in `gh help`. Reported from GitHub's documentation
  and from the cycle, not measured: that a push cannot write a pull
  request's ref, that an object no ref names stays readable, that a
  deleted repository may be restored for 90 days, and what a repository
  loses with its deletion. Nothing was deleted, pushed or rewritten on
  GitHub to write it.
- **Impact.** [asks: checkout-script] [writes: protect] A minor version:
  managed files move, two of them in what they execute. A product that
  carries `scripts/checkout-dependency.sh` and
  `scripts/checkout-dependencies.sh` **re-adopts** to receive them, as for
  the scripts' moves of 0.61.0 and 0.63.0: moving its socle pin without
  re-adopting reads `check` exit 2 on those files. The first stops on a
  `repository` line its reader does not match, or on a second one, where
  it cloned the organisation's repository, and changes nothing for a
  well-formed pin: the three `repository` lines of the fleet are in that
  shape. The second also brings the socle's tag to the checkout it makes
  of the socle, as a label and nothing more. No declaration changes, and a
  build reads what it read. The managed texts move too, prose only, and no
  selector names that: **re-adopt with your next release**, as any
  adoption travels; nothing is to be changed by hand. Three files drift on
  a product the socle releases — `AGENTS.md`, `CLAUDE.md` and
  `.claude/skills/maelys-release/SKILL.md` — and the first two on any
  other repository: a product that moves its socle pin without re-adopting
  reads `check` exit 2 on them, pins or no pins. One command writes
  differently on GitHub. `protect DIR --apply` now also reads the
  `release` environment of a product the socle releases and writes it when
  it is missing, unlimited, limited to protected branches — a limit it
  **replaces** by tags `v*` — or without its tag rule; one that already
  limits deployments to tags `v*` is not written. A refusal of `protect
  --apply` is now a result with exit 2 and `refused` in its data, no
  longer an error with exit 1: a script that reads `error.code` for it
  reads `data.refused` instead. `protect` also exits 2 for a product that
  declares `[gate] reviewer` while its environment requires nobody, and
  for a policy beside the tag rule. Nothing else asks a gesture, and
  nothing else turns red. `check` re-executes the socle a product pins, so
  a product reads what `check` gains only once it has adopted this
  version. All of it is notes, never a violation: an address git made up,
  which `adopt` run from this version also says at that adoption, and a
  `VERSION` no tag carries, both said to an author and silent in CI; an
  entry `cut` will not read; a pin whose commit is written out again in
  another tracked file; and one line saying what the privacy guard
  searched and read, with a note for each family it found, naming the
  place and never the value. `declarations` answers one more key,
  `unreleased`, empty where no pin says it. A repository whose changelog
  carries `## 0.0.0` above its first release reads one note, and may
  delete that entry. `preflight` words three answers differently — the
  remedy for a missing or unlimited environment, an environment limited to
  protected branches, the line that names a reviewer — and notes a public
  repository whose secret scanning or push protection is off. `rehearse`
  runs as the socle a product pins too, so its result changes at the next
  adoption: a script that reads its JSON finds four more members, and a
  fifth on a check; `rehearse --check` on a product whose `ci.yml` passes
  its own `check_command` now runs that line, or refuses when it cannot
  read it for certain, and one that calls a tool the container does not
  have stops on it and says where to declare it. Three things are each
  repository's choice and written by nothing otherwise: the pre-push hook,
  `maelys-release hook DIR --apply` in a clone that wants it; the refusal,
  `[privacy] refuse`; and a pin marked `unreleased`, which a product
  writes from this socle with `dependencies` and which `check` reads once
  the product has adopted — a pinned socle that predates `[privacy]` says
  so as a violation, and one that predates `unreleased` ignores the line,
  grammar included. The strict reading of a pin asks nothing of the fleet
  as measured: 62 pins, none refused.

## 0.63.3 — 2026-10-10

- **`cut` reads back what GitHub says of the signature it pushed.**
  Reported from the first release of a new product, and read on GitHub
  before anything changed: its release commit is signed and unverified,
  reason `no_user`, because the clone had no `user.email` and git signed as
  `user@hostname`. The gate reads the key and cannot know that: only
  GitHub ties an address to an account, and only once the commit is there.
  The first stop now asks, between the pull request and the wait. A commit
  GitHub does not verify stops the command with GitHub's reason and the
  lines to run — the commit signed again and replaced on its branch, or
  the key registered on GitHub — and the same command then reads the
  result, on the first stop or on its resumption. Nothing is undone: the
  release commit may carry a changelog entry that exists nowhere else. An
  answer GitHub did not give is a note.
- **The tag is verified against the file the gate read.** After signing,
  the second stop ran `git tag -v`, which reads
  `gpg.ssh.allowedSignersFile` from git's configuration — a setting the
  gate never asked for. A new clone passed every check, signed, and could
  not verify its own tag; the product that reported it had pointed the
  setting into a dependencies directory that a clean removes. The
  verification is now given the socle's allowed signers, the file the gate
  and the release workflow read. The setting is no longer needed to cut.
- **The framework of 0.7.0 and the contract it implements.** maelys-cli
  moves from v0.6.0 to v0.7.0, and agent-cli-spec from v2.12.0 to v2.15.1
  — the pair, and in that order: measured before moving anything, the kit
  of v2.14.0 fails two checks against the module of v0.6.0 and the kit of
  v2.15.1 three, and none against the module of v0.7.0. The kit of v2.15.1
  passes 543 checks against this command and fails none; fish is skipped
  where it is not installed. Not a line of this repository's own code or
  tests moved for it, and the catalog `describe` returns is unchanged, so
  `docs/cli.md` and `docs/cli-contract.json` are the same bytes.

  What a caller of this command may notice comes from the framework:
  `COMMAND --help --format jsonl` is refused as `help COMMAND --format
  jsonl` is, where it used to exit 0 having written nothing; an option
  given without its value at the end of the line, and a word starting with
  one dash, are refused in the name of the command and no longer of
  `unknown`; `--help` on a line whose option requires another that is
  absent gives the help instead of failing. `render TEMPLATE OUTPUT
  [KEY=VALUE...]` takes an operand that starts with a dash after `--`, as
  it already refused one before it; no workflow of the socle passes one.
- **Not done here:** `preflight` does not say that `user.email` is unset.
  It would be one more read of git's configuration in a command whose
  every host call is recorded in the reference, and that recording is its
  own change. `cut` holds the release either way.
- **Impact.** [asks: nothing] [writes: cut] Nothing for a product to do.
  A release cut from a clone whose identity GitHub does not know now stops
  at its pull request instead of merging an unverified commit. The
  vendored framework is this command's own: a product pins and adopts its
  own maelys-cli, and no managed file moves.

## 0.63.2 — 2026-10-09

- **`migrate` describes the commit it clones.** Reported by maelys-system
  after its own migration, and all three reproduced on a fixture before
  anything was changed. The plan was read from the working tree while both
  sides were cloned from HEAD, so the two disagreed wherever the tree did.
  With `VERSION` at 0.12.3 uncommitted over a HEAD at 0.12.2, the prose of
  HEAD arrived under the version of the tree. And the pin took line 1 from
  the nearest tag and line 2 from HEAD: past the tag, one pin naming two
  commits — which `dependencies` refuses, as a tag that moved, in the very
  repository `migrate` writes it into. `--apply` now refuses an uncommitted
  change to a tracked file and a listed document that was never committed,
  before anything is written; `VERSION` is read at HEAD; and line 1 is what
  `git describe --tags` says of HEAD — the tag when HEAD carries it,
  `vX.Y.Z-N-gSHA` past it, which resolves to line 2. The plan is unchanged
  and is still answered on any tree.
- **The commit on the product's side is under the rule of its files.**
  `migrate` refuses to write the name of the documentation repository into
  a file of a product that does not declare `[docs] named`, and wrote it
  into the commit message of that same product without asking: the one line
  the refusal did not read. maelys-system is public and rewrote the message
  by hand before merging (maelys-system#43). The message now names the
  destination only where the files may.
- **The release verifies its provenance with the command a user is given.**
  A reader outside the fleet tried `gh release verify` on maelys-system
  v0.12.2 and was told "no attestations for tag". Measured: the release is
  not immutable (`immutable: false`, the setting is off on the repository
  and on the organisation), and that command reads an attestation GitHub
  writes only for an immutable release. The per-file attestations are
  there, and `RELEASING.md` has given the command that reads them since it
  was first written — `gh attestation verify FILE --repo OWNER/REPO
  --signer-repo maelys-dev/maelys-release` — but nothing had ever run it
  from one end to the other. `release.yml` now runs it on every file
  `SHA256SUMS` names, in the publishing job and **before** the release is
  published: a package that cannot be verified is not announced. The job
  takes `attestations: read` for it, which every caller already grants
  above. The conventions say what each of the two commands answers, and why
  the fleet's releases cannot be made immutable by a setting alone: three
  places of these workflows write to a release after it is published.
- **Impact.** [asks: nothing] [writes: migrate] Nothing for a product to
  do. The release step arrives with the next adoption and asks the caller
  for no new permission. What `migrate` already wrote is not rewritten, and
  two pins it wrote are in the shape described above: in the documentation
  repository, the pin of maelys-cli names `v0.5.29` and a commit two past
  it, and the pin of maelys-http names `v0.1.14` and a commit six past it.
  Each is corrected there, by writing on line 1 what `git describe --tags`
  says of the commit on line 2.

## 0.63.1 — 2026-10-08

- **The latest framework and the contract it implements.** maelys-cli moves
  from v0.5.35 to v0.6.0, and agent-cli-spec from v2.8.1 to v2.12.0 — again
  the pair, since v0.6.0 implements exactly v2.12.0. The kit of v2.12.0
  passes 513 checks against this command and fails none; fish is skipped
  where it is not installed. The catalog `describe` returns is unchanged.

  The framework changed how help is laid out: the overview names each
  command with its summary, and a command's usage is on its own page,
  wrapped. One test of this repository asserted the old page; it now holds
  what this repository declares — the command is listed, its usage carries
  its operands and options in order, a hidden option stays out of both.
- **The artifact actions at one version.** `release.yml` and `channel.yml`
  pinned `upload-artifact` at v4.6.2 and `download-artifact` at v4.3.0,
  while the six other workflows pinned them at v7 and v8 — for a month, and
  by nobody's choice: the two files were rewritten on 10 September, five
  days after the pins had been refreshed, from an older memory of them.
  All twelve uses are now at `upload-artifact` v7.0.2 and
  `download-artifact` v8.0.2. What `release.yml` relies on is kept, and
  read in the action's own README at that version before moving: a
  download by `pattern` without `merge-multiple` leaves each artifact in a
  directory of its own name, which is what keeps two targets' files apart
  in `incoming/dist-TARGET/`. And a rule holds it from the files: one
  action, one commit, across every workflow of this repository.
- **Impact.** [asks: nothing] [writes: nothing] Nothing for a product to
  do: the vendored framework is this command's own, the actions are in the
  socle's reusable workflows, and no managed file moves.

## 0.63.0 — 2026-10-08

- **`maelys-release completion` completes.** The framework this command is
  built on moves from maelys-cli v0.5.23 to v0.5.35, and the contract's kit
  from agent-cli-spec v2.4.0 to v2.8.1 — the pair that framework
  implements. Both pins of `dependencies/` move with it.
  Measured before moving anything: the kit of 2.8.1 run against the socle
  **as released** fails twice. Under the bash that macOS ships, 3.2, the
  completion script offered file names where it should offer the command's
  words; under zsh it did not fall back to files when the command had
  nothing to say. Twelve versions of the framework had passed, one of them
  saying in its own changelog that the scripts did not complete, for every
  product built on it — and this command has been installable by Homebrew
  since 0.62.0. With the pair moved: 509 checks pass, none fails.

  Two tests of this repository had frozen what the contract does not fix.
  One read the kit's third verdict — `passed: null`, a check it could not
  run — as a failure, so a shell absent from the machine failed the
  program; a skip is now accepted only when it says a tool is not
  installed. The other asserted completion candidates in sorted order,
  where the contract fixes none and the kit compares sets.

  Not moved: the kit of 2.9.0, published the day before this, which the
  framework at v0.5.35 does not implement yet. And not closed: a text
  renderer that raises still reaches the terminal as a Python trace — that
  code is unchanged upstream.
- **A pin one job reads is cloned by that job, and by nothing that clones
  them all.** Asked by maelys-http, with the measurement: its second
  Mbed TLS pin, `mbedtls-4`, serves one job of its own, and the socle's five
  shared jobs and three release builds cloned it too — submodules and all,
  without reading a file of it. `check (linux)` went from 6 s to 52 s,
  `check (linux-arm64)` from 6 s to 39 s, `check (macos)` from 9 s to 19 s;
  on a private repository those macOS seconds are billed tenfold. And the
  cost was invisible: it took comparing two runs to find it.

  A pin may now say `on-request`, a third attribute beside `repository` and
  `submodules`. The loop of `scripts/checkout-dependencies.sh` skips it and
  says so; `scripts/checkout-dependency.sh NAME` clones it as before, which
  is what the job that reads it already calls. It is still one declaration:
  `check` and `cut` judge its tag and its commit as any other, and `check`
  says what it is. `dependencies DIR` names it and leaves it; `--all`
  brings it. A release build of the older layout, which names its pins in
  `release.yml`, leaves it out. An older socle ignores the line and clones
  as before, so the pin and the adoption can come in either order.

  And the loop prints how long each clone took, on stderr, for every pin of
  every product: `checkout-dependencies: NAME cloned in Ns`.
- **A job of the socle that hangs is cut.** Reported by maelys-egress, and
  exact: not one job of the socle's eight workflows carried
  `timeout-minutes`, and a product cannot add one — GitHub refuses it on a
  job that calls a reusable workflow. Three of egress's own jobs sat in
  `apt-get update` on a hosted runner, one for an hour until it was
  cancelled by hand; a release build doing the same would hold its runner
  for six hours after a signed tag. The sixteen jobs that run on a runner
  are now bounded, at about five times the longest green run measured on
  eight repositories of the fleet: 30 minutes for `check`, `fuzz`,
  `sanitizers`, the legs and `bottle`, 45 for a release `build`, 15 for a
  `publish`, 10 for the short ones. `docs/conventions.md` has the table.

  And `apt-get update` is cut after two minutes, by `timeout`: the form it
  replaces, `update || warning`, covers an update that fails, and the one
  that hung never returned to reach its `||`. Measured on Ubuntu 24.04: a
  command that never returns is cut at the bound with exit 124, one that
  ignores the signal is killed ten seconds later, one that returns is left
  alone. Not proved: that the install which follows succeeds on the
  image's own lists.
- **Impact.** [asks: checkout-script] [writes: nothing] A minor version: a
  managed file moves. A product that carries `scripts/checkout-dependencies.sh`
  **re-adopts** to receive the new loop — moving its socle pin without
  re-adopting reads `check` exit 2 on that file. Nothing else: `on-request`
  is opt-in, and a product that writes it nowhere clones what it cloned.

## 0.62.3 — 2026-10-03

- **`dependencies` prints its plan when the socle's own checkout is behind
  its pin.** A product that had just raised its pins asked for the plan and
  got a Python trace, `KeyError: 'previous'`, where `--format json`
  answered. The plan's entries were built in two places: the pins' wrote
  the commit a refresh starts from, and the socle's own — written apart,
  sixty lines below — did not. Only the text renderer reads it, so the
  defect needed three things at once: a product that calls the socle, a
  checkout of the socle left at the previous pin, and the text form. No
  test covered the socle's line at all.

  One function builds every entry now, for a pin or for the socle, so the
  shape cannot be two shapes again. Three tests: the socle's line with its
  checkout behind the pin, which fails with that `KeyError` without the
  fix; the text and the JSON agreeing on every action, in order; and every
  action rendered from what the builder gives it.

  What this does not close: a renderer that raises still reaches the
  terminal as a trace rather than as an agent-cli/v2 envelope. That is in
  the vendored framework, which is not edited here; it belongs to
  maelys-cli.
- **A formula's own test runs, on the bottle a user pours.** Relayed from
  maelys-oci: `tap.yml` built the bottle and linted the formula, and no job
  of a release ever ran the formula's `test do` block. maelys-oci shipped a
  formula whose test failed on every machine that installed it — pouring a
  bottle rewrites a library path in the binary and re-signs it, which
  invalidated a digest the product had recorded at build time. The machine
  that builds a bottle never pours one, so no test there could have seen
  it. The bottle job now pours the bottle it just attached to the release,
  from that release, exactly as `brew install` does, and runs `brew test`
  on what was poured. A failure stops the job, and the publish job, which
  needs it, never pushes the formula to the tap. Not on a private
  repository, whose release assets do not download without credentials:
  the job says so in a notice.
- **Impact.** [asks: nothing] [writes: tap] Nothing for a product to do. A
  product that publishes a formula with bottles has its formula's test run
  on a poured bottle at its next release, and a test that fails there now
  keeps the formula out of the tap instead of shipping it.

## 0.62.2 — 2026-09-29

- **The socle obeys, on its own workflows, the rule it writes on a
  product's.** Three defects of one class on 2026-09-25, all on the socle
  and none on a product: its formula job granted `contents: read` where
  `tap.yml` writes three scopes, so the run failed before a single job
  started — no jobs, no log; and it passed `secrets: inherit`, which
  forwards only the secrets already bearing the names the called workflow
  declares, so the formula was rendered twice with no credentials to push
  it with. The socle writes both on every product that calls these
  workflows. Nothing held it to its own, because its workflows are not the
  ones `adopt` generates — and that is by design, this repository's release
  mechanism is its own.

  So the rule is read rather than generated: `called_workflow_needs` takes,
  from a reusable workflow, the permissions its jobs ask and the secrets it
  declares; `caller_faults` measures a calling job against them. The tests
  apply it at both ends — every job of this repository that calls one of
  its own workflows, and every job `adopt` writes into a product
  (`release.yml`, `tap.yml`, `channel.yml`) — and refuse the exact shape
  v0.62.0 shipped, which reports five faults. Only a write is claimed: what
  a caller needs for a read depends on the repository's default token,
  which the socle neither sets nor sees.

  This closes that class, not the exemption itself: the socle's own
  machinery still is not the machinery it writes. What it can be held to is
  every rule that can be read from the files rather than asserted, and this
  is the first one.
- **Every write to a remote is read back.** `protect` learned this in
  0.58.0, after two products lost a setting under a write whose plan named
  something else: it re-reads what it wrote and fails on anything that
  moved. The same review asked the obvious next question — whether `cut`,
  `tap` and `migrate` do the same — and the answer was no. Measured, one
  command at a time: `cut` read the pull request back but not the branch it
  had pushed, and read the tag's signature from GitHub without ever
  comparing **which commit** that tag names; `tap` and `migrate` read the
  exit status of `git push` and called it published.

  An exit status is not a reading: it says the transport succeeded, not
  that the remote holds what was meant. So `writes.py` holds the three
  shapes, and the three commands use them — `confirm_ref` for a branch
  nobody else writes, `confirm_tag` for a tag, by its **peeled** ref
  because that is what says which commit it names, and `confirm_contains`
  for the tap's one branch, where every product of the fleet publishes and
  one landing a second later must not read as a failure. Unreadable stays
  apart from absent, as it does everywhere else in this package.
- **An Impact line asks the condition, not the visibility.** Two products
  read "0.60.0 and 0.61.0 ask you a gesture", checked three conditions by
  hand, and found that none of them held. The marker said `public` — which
  names who could be subject to the rule, where what actually asks is
  **carrying the line**: a prose file that names the documentation
  repository. The socle already reads exactly that, for the violation of
  the same name; it simply never offered it as a selector. It does now,
  as `names-documentation`, and the two lines that asked it say so. Their
  prose is untouched: a published entry keeps its words, and only its
  selectors are made exact.

  `old-legs` shows what a selector can be: it reads what the default
  branch requires and answers **unknown** rather than false when GitHub
  cannot be asked. A selector that names a property of the repository
  instead of the condition costs its reader the verification it was
  supposed to spare them.
- **The boundary is written down.** `check` and `adopt` verify the form of
  the release machinery — the files the socle writes, the pins, the
  declarations, the conventions — and never the product: not its build,
  not its tests, not whether what it publishes is correct. A product that
  had just fixed three defects of its own observed that all three had
  passed under an entirely green socle. That is not a gap; `make check`
  belongs to the product, and a socle that judged a product's correctness
  would be claiming knowledge it does not have. It is written in
  `docs/conventions.md` because the boundary is invisible from outside,
  and a socle this strict about its own surface invites the belief that it
  covers more than it does.

  This page is the socle's own, not one of the managed texts a product
  receives, so the version stays a patch: nothing moves in a product, and
  nothing is asked of one.
- **`protect` observes pull requests, and nothing else.** A product read a
  plan proposing `build (…)` and `publish` — the jobs of its *release*,
  which had run on the tip of its default branch because the tag pointed at
  that commit. Applied, that protection would have blocked every pull
  request, since those jobs never run on one; the operator wrote the
  protection by hand instead, against the convention this command exists to
  hold: **derived, never typed**.

  The reader said in its own words that the evidence is pull requests and
  never the tip — and then fell back on the tip when no merged pull request
  could be read. It no longer does. A repository with nothing merged to
  read has no evidence of what its own checks are called: the plan proposes
  the socle's contexts alone and says so, with the sentence that ends it —
  merge a pull request, then run this again to add what it produced.
- **`preflight` renders the formula, and brew reads it.** A product
  published a version with no formula in the tap and had to cut the next
  patch for that alone. Nothing between `preflight` and the tag ever looked
  at the template: the first thing that did was the release itself, at the
  one moment nothing can be retried cheaply.

  A full render cannot happen before the tag — it hashes the archive of a
  tag that does not exist yet — but everything else can. The template is
  substituted with the values that tag will produce, **an unrendered
  placeholder is a refusal** with the placeholder named, and `brew style`
  reads the result under the formula's own file name, because brew checks
  the class name against it. Without brew, the formula still renders and
  the line says the style is read at the tag: a note, not a failure. A
  product whose own script renders is named, not guessed — that script
  hashes an archive that does not exist yet either.

  Measuring it on this repository found the rule's own false positive
  before any product could: with the fleet's tap installed, `brew style`
  reports `Lint/DuplicateMethods` on the rendered formula, naming the tap's
  own copy of the same class. The runner that lints at the tag has no tap,
  so that offense exists on a maintainer's machine and nowhere else — the
  worst place for a false refusal, since that is where `preflight` runs. A
  duplicate whose other definition is in **another file** is set aside and
  reported as a note; two methods of the same name inside the template name
  that file twice, and stay a refusal.
- **The compiler reaches the command, not its argument list.**
  `check-product.yml` appended `CC=clang CXX=clang++` to the fuzz and
  sanitizer commands. For `make` that is a command-line assignment — which
  is precisely what a Makefile that assigns `CC` itself needs, and why the
  words were there. For anything else they are **two positional
  arguments**, and a product's fuzzer was handed `CC=clang` as an argv
  entry. On an `a && b` they reached the last command only.

  `MAKEFLAGS` says the same thing to make without writing a word on the
  line. Both jobs now carry `CC`, `CXX` and `MAKEFLAGS=CC=clang
  CXX=clang++` in their environment, and run the declared line as written.
  Measured rather than asserted: with the environment alone a Makefile
  assigning `CC` keeps its own value — the defect the appended words were
  covering — and with `MAKEFLAGS` clang wins, for every command of the
  line. A script now receives no arguments it did not ask for.

  Written in `docs/conventions.md` under Fuzzing too, because this is the
  kind of thing a product otherwise discovers from a failure.
- **`docs/cli.md` is generated where a command line exists, not only where
  the file does.** Relayed by a product, and worse than reported: the
  condition read "the product has the generator **and** the file already
  exists", and the note that explains an absent reference was written for
  the other case — a product that pinned maelys-cli and shipped a command
  got no reference **and** not a word about it. Silence is the one answer a
  socle must never give.

  It now generates where there is a command to describe. Measured on the
  fleet's ten repositories first: the two that pin maelys-cli both carry
  the file already, so nothing changes for anyone today — what changes is
  what the next product finds. A library on the framework, whose templates
  are all `lib*`, is told **why** it has none. And a generator that cannot
  run — an unbuilt product — leaves no file at all where it used to be able
  to write an empty one.
- **The way out of a renamed check, printed where the problem is.** The
  socle knows its own legs, so a rename of its own carries an alias and
  nothing locks. It knows nothing of `sanitizers`, `fuzz-smoke` or whatever
  a product calls its jobs — those are read from what its **merged** pull
  requests produced. A product that renames one is therefore caught twice:
  the old name is required and never reports again, which blocks every
  merge, and the new name is proposed only once a merged pull request has
  produced it, which cannot happen while the old one blocks. The path out
  existed — `--allow-narrow`, merge, `protect --apply` again — and lived in
  an error message. `protect` now prints it under the `DROP` lines, and
  `docs/conventions.md` states it beside the socle's own rename.
- **And `rehearse` says in the conventions what it refuses.** A worktree
  and a submodule checkout carry a `.git` **file** naming a directory
  elsewhere on the host, which the container does not have. The command has
  refused them since the day maelys-oci reported it; only the code said so.
- **Three more rules the socle keeps for a product, read on its own
  files.** Every `uses:` pinned by a commit and not a moving tag; a
  top-level `permissions:` on every workflow; and a workflow that runs on a
  tag taking a `workflow_dispatch` with that tag, so a failed publication
  is replayed on the tag it already has. None of the three is broken today
  — that is the point. The three defects of 2026-09-25 were rules held for
  nine repositories and not for the one that writes them, and each was
  found by a release failing rather than by a test.

  Writing them found two defects of their own, both in the rule and not in
  the files. The first pattern read `uses:` and not `- uses:`, so it
  inspected **nothing** and passed on an `actions/checkout@v7` put there to
  catch it; it now counts what it read and refuses to pass on an empty
  reading. And `permission_block` looked for `permissions:` at any
  indentation, so on a workflow whose top-level block is missing it
  answered with a job's own — `workflow_permissions` reads the top-level
  key as a top-level key, which also corrects what a called workflow is
  measured to ask of its caller.
- **And the rule for the next one is written down.** A selector names the
  **condition**, not the audience — with `old-legs`, `names-documentation`
  and now `checkout-script` as the models, and `unknown` rather than
  `false` for what GitHub will not say. `checkout-script` replaces `pins`
  in 0.61.0's line: that version changes a script the socle does not write
  for every product that pins, since one declaring `[ci] own` carries
  none and was asked a gesture it had no file to make.
- **Impact.** [asks: nothing] [writes: cut, migrate, tap] Nothing for a
  product to do. The rules measure what the socle already writes, and the
  fleet passes them unchanged; what changes is that `cut`, `tap` and
  `migrate` stop when a remote does not confirm what they pushed, where
  they used to report the exit status of the push as a publication.

## 0.62.1 — 2026-09-25

- **The socle's own formula workflow starts.** A called workflow may not
  ask for more than its caller allows, and `tap.yml`'s bottle job asks for
  `contents`, `id-token` and `attestations`; `formula.yml` granted
  `contents: read`. The run of `v0.62.0` therefore failed **before a single
  job started** — no jobs, no log, only "a workflow file issue" — and the
  formula never went out. The socle writes those permissions on the calling
  job of every product that calls `release.yml`; it had not written them
  for its own. Reproduced on a branch by hand, corrected, and measured
  there: `signed`, `formula / render` and `formula / publish` all green.
  Nothing reaches a product: this workflow runs on the socle's own tags.
- **And it carries the tap credentials by name.** `secrets: inherit`
  forwards only the secrets whose names match what the called workflow
  declares, and `tap.yml` declares `tap_token` and `tap_signing_key` —
  which no organisation secret is called. So the formula was rendered,
  linted, and left as an artifact with `no tap credentials`, twice, while
  the secrets were in scope. The socle writes that mapping on every
  product that publishes a formula; it had not written it for its own —
  the third time in one day that a rule held for nine repositories and not
  for the one that writes it.
- **And that formula is replayed on the tag it already has.** `formula.yml`
  takes a `workflow_dispatch` with the tag to publish, as `release.yml`
  does: a publication that failed is repeated on its existing tag, never by
  moving one.
- **A fetch that never lands leaves nothing behind.** `git init` makes the
  directory before the fetch can fail, so a commit the network, the remote
  or a typo puts out of reach left a repository with no commit in it under
  `~/.cache/maelys-release/`. Nothing read it and nothing removed it: a
  cache of fifty-two checkouts held four such shells, one of them naming a
  commit GitHub no longer serves, which no later call could ever fill. The
  directory is now removed when the fetch fails — and only once proved
  empty, nothing beside `.git` and no commit to lose, because this is the
  one place the socle deletes in a directory it made. A checkout that
  carries either stays where it is.
- **And the self-test writes in its own cache.** The same cleaning found a
  `migrate-maelys-fixture/` in `~/.cache/maelys-release/`, written by every
  run of the suite: `migrate --apply` without `--push` keeps its two clones
  in the cache the caller names, and the product fixture named the one of
  whoever ran the tests. Each fixture now carries its own, in its temporary
  directory and in `os.environ` too, because a command started in the test
  process does not read the fixture's copy of the environment. Measured on
  the whole suite: 539 tests, and `find ~/.cache/maelys-release` reports
  nothing written since it started.
- **Impact.** [asks: nothing] [writes: nothing] Nothing for a product.

## 0.62.0 — 2026-09-25

- **The command installs, and an installed copy knows its own commit.**
  `brew install maelys-dev/tap/maelys-release` renders from the tag's own
  source archive, so this repository still publishes no artifact and its
  release is still the signed tag alone — the formula is a pointer to it.
  What made an installation useless until now was the pin: a product names
  the socle by commit, and a copy without `.git` could not say which commit
  it was, so it refused every write and handed back a `git ls-remote` to run
  by hand. The archive carries it now. `INSTALLED.pin` holds two
  `$Format:` placeholders that git expands when it builds the archive of a
  tag — the tarball a formula downloads — in the two-line shape every
  `dependencies/*.pin` already uses. Read closed: forty hexadecimal
  characters and a tag that is this copy's own `VERSION`, or the refusal
  stands and names the `--socle-sha` to pass. A copy whose two halves
  disagree is refused outright. Measured on git itself, in the suite: the
  archive carries the commit, the checkout keeps the placeholder, and a
  product created from an installed prefix carries the right pin.

- **A release is signed by a key the fleet names.** GitHub's `verified`
  says the key belongs to some account, and every account that may push a
  tag to a product has such a key: it answers a different question from
  "may this key sign a Maelys release". `share/allowed-signers` answers
  that one, in the ssh `allowed_signers` format, and the release workflow
  verifies the tag's own signature against it — read at the socle commit
  the product pinned, through `job.workflow_sha`, so the list travels with
  the version a product adopted rather than with whatever the socle's
  default branch holds today. **That commit is read where GitHub puts it**:
  the first candidate read `github.job_workflow_sha`, which GitHub itself
  calls a documentation bug — it exists as an OIDC claim and never in this
  context — and the pilot measured it **empty in a real run**, its v0.2.0
  stopping on `the reusable workflow's own commit is unknown` and costing
  that repository a version. Read from a description, the property was
  right; run, it was not there. The step also refuses a socle that is not
  the one the tag pinned: a replay started from a branch runs another
  socle, and stops in seconds rather than at `publish` after three builds.
  Every product's CI now prints, as a notice, the commit GitHub says it is
  running beside the one its `release.yml` pins. `preflight` and `cut` read the same file
  before there is a tag and name the key this checkout would sign with: a
  refusal after the push would cost a version, since a published tag is
  never moved. Fails closed at every step — no reusable-workflow commit,
  no file, an empty file, no matching principal, a signature that does not
  verify. It stands **beside** GitHub's verdict and not in its place: the
  workflow still requires `verification.verified` first. A key is retired
  with `valid-before` and never deleted, or a past release becomes one
  that cannot be replayed on its own tag — and since an ssh signature
  carries no timestamp, the workflow judges that option at the tag's own
  **tagger date**, read from the payload the signature covers, while
  `preflight` and `cut` judge at today. Judged at the clock instead, a
  retirement would break every tag that key ever signed, on the day it
  happened: measured, then corrected. The same reading holds the other
  options a line may carry — `valid-after`, `cert-authority`,
  `namespaces` — at both ends, rather than matching the key material and
  ignoring what stands in front of it. The fleet signs in ssh, so
  `gpg.format = openpgp` is refused before the tag rather than after.
  Measured on the published v0.60.0 tag, whose signature still verifies
  against this file once its key is retired, and in the suite on a tag
  signed for the test.
  **A retirement retires, and rotation is not revocation.** The first
  reading judged those options at the clock, which broke every tag a
  retired key had ever signed; the second judged them at the tag's own
  tagger date, which a stolen key writes itself — measured, a tag signed
  today and dated to August walks through its own retirement. Both
  workflows read `verification.verified_at` now, the moment GitHub saw the
  tag, which the signer does not write and which a replay of an old tag
  reads unchanged; a verdict without that date stops the release. And the
  file says what it is for: these options **rotate** a key. Revoking one is
  removing it from its GitHub account, which every release workflow of the
  fleet already answers to, at every pin, the same evening — `SECURITY.md`
  says it in order. `check` also refuses a time in a shape ssh-keygen does
  not read, rather than accepting what the release will refuse.
  **`cut` judges the right list.** It never relocates to the pinned socle,
  so it read the list of whichever socle was running: ok here, refused by
  the workflow after the tag was pushed, and a published tag is never
  moved. It fetches that one file at the pinned commit now.
  **Who may sign, and how a key is retired**, are written in `SECURITY.md`:
  the maintainer of this repository decides, a key enters by a pull request
  whose commit is **signed by the key it adds** — the only proof that the
  asker holds the private half — and an operator who is not that maintainer
  counts the steps before relying on it. Naming the authority is a
  governance choice; it is written down so that it is one.
  **`signers` prepares a line, and `check` holds the file.** Writing an
  allowed signers line by hand is how a `namespaces` gets misspelled and a
  `valid-before` gets a separator ssh-keygen refuses — `ok` here, refused
  after the tag is pushed. The command lists what the file says, with the
  fingerprint of each key and what would refuse it today; adds a line from
  a public key file, refusing a private key, a duplicate, a key ssh-keygen
  cannot read, and a missing principal; and retires one by writing
  `valid-before`, **never** by deleting a line. It writes one file, makes
  no GitHub call, and prints the steps that follow it — the pull request
  signed by the key it adds, the socle release, the adoption. The
  invariant is not in the command, since a hand can edit the file without
  it: the socle's own CI compares the file with the base branch and
  refuses a line removed, a retirement dropped or a `valid-before` moved
  later.
  **The socle holds itself to it.** It does not run `release.yml` — its
  release is the signed tag alone — so the rule would have bound nine
  products and not the repository that writes it. The publication its own
  tags now have, the Homebrew formula, waits on the same sequence: the tag
  names the `VERSION` its commit carries, it is annotated, its commit is
  already on `main`, and its signature verifies against the allowed signers
  **that tag itself publishes**, at its tagger date. Reading its own list
  would be a circle if the commit were not required to be on `main` first,
  where the branch's rules stand. A tag that predates the file publishes
  nothing, which is the honest answer for one.

- **Impact.** [asks: nothing] [writes: nothing] Nothing to do for a
  product: both concern whoever runs the command and whoever signs a tag.
  A product that signs with the key the fleet already uses — which is all
  of them, measured — sees the same tags verify; one whose operator signs
  with another key, or in another format, learns it at `preflight`, before
  the tag rather than after the push. The formula and the archived pin ask
  nothing of a product at all: it is still adopted by a socle at a tag,
  pinned by commit, and reads the same files.

## 0.61.0 — 2026-09-25

- **A private pin can travel to a runner that may not read it.** The macOS
  leg of maelys-warden cloned four public pins and failed on the first
  private one, `could not read Username`, on a runner that holds no
  credential and, under the fleet's secrets policy, must not: its machine
  is shared by several repositories. A new reusable workflow,
  `carry-dependencies.yml`, bundles the pins its caller names on a machine
  that may read them, one git bundle per pin, kept one day;
  `check-product.yml` takes the artifact in `carried_dependencies`, and
  `scripts/checkout-dependency.sh` clones from a bundle when
  `MAELYS_DEPENDENCY_BUNDLES` holds one, checking the pinned commit by its
  hash. **A managed text changes, so this is a minor**: a product re-adopts
  for its checkouts to read bundles, and adds the carry job and the input
  to its `ci.yml` by hand — what travels is its decision. `adopt` keeps the
  carry's `uses:` line at the check's commit. The artifact is readable by
  whoever reads the product's Actions while it lives; the conventions say
  so where the mechanism is described.
  `declarations` reports what travels under `carried` — the pins, the
  runner of each carry, and what it could not read — so that the fleet
  stops expecting a direct credential on a runner fed by bundles. `check`
  reads the carry's `uses:` line back and refuses a commit that is not the
  check's: a pin held at the end that writes is a pin nothing holds
  between two adoptions, and bundles made by one socle feeding the check
  of another is the second contract this exists to prevent.

- **A text naming the documentation repository is refused.** The note of
  0.60.0 becomes the violation it announced: `check` exits 2 on a prose
  file — Markdown or plain text, `CHANGELOG.md` and the managed block
  apart — naming the repository in a product that does not declare
  `[docs] named`. Measured the day of the cut on nine main branches.
- **The socle's texts carry no private name.** A public socle that spelled
  a private repository's name in its conventions, its command reference
  and its block texts was the leak its own rule forbids. `[docs] named`
  now carries the repository it names, `named OWNER/NAME`, and the managed
  block renders what the declaration says; the bare word is refused with
  the reason (no product declared it: measured on nine repositories, so
  nothing was announced). `migrate` requires `--documents-repository`,
  which maelys-platform names with the list it produces; the conventions
  describe the migration without spelling its destination. The name stays
  in one place, a constant in code: the checker's knowledge, which the
  reading end needs to check anything at all. Measured: zero notes on the
  socle's own repository, held to the rule with no exception.

- **`check` says when it detects no fuzzing.** A product with no harness
  in `tests/fuzz/` or `fuzz/` and no fuzz job was told nothing; maelys-cli
  named the blind spot. It is a note, worded for what the reader can see —
  "no fuzzing detected by the conventions" — because a harness elsewhere or
  a fuzzer run outside `ci.yml` is invisible to it. The reader also reads
  the value of `fuzz_command`, not its presence: an empty or commented
  command runs nothing, and the note says so. Measured at four ends on the
  fleet: a product the socle fuzzes, one that fuzzes in its own job, one
  with neither, and a fixture with an empty command; no false verdict.
- **The conventions say what `before` is not.** 0.60.0's record of what
  `protect` read before writing is a diagnosis, not a restorable backup:
  rulesets reduced to their contexts, classic settings normalised, nothing
  recorded by the versions before. The conventions say so, and how to put
  a protection back by hand — read the full state through the API, compare
  with `before`, write only what moved. No `restore`, and none planned.
- **One rule for the documentation repository's name, at both ends.** The
  rule — a repository that does not declare `[docs] named` carries the
  name in none of its files — was applied site by site over three
  versions, the managed blocks (0.58.0), the seed and `migrate` (0.59.2),
  the seeded texts (0.60.0), each after a product found the next site. One
  search over every tracked file of the fleet, done once, found two more:
  maelys-egress's `examples/README.md` and maelys-cli's `AGENTS.md`, both
  rewritten by `migrate` before 0.59.2. Now one predicate, read at the two
  ends there are: `check` scans every tracked file (the managed block and
  `CHANGELOG.md` apart) and notes each file with its lines — the note that
  becomes a refusal in 0.61.0, as announced; and `plan` and `migrate`
  refuse to write a file carrying the name into a repository that does not
  declare the word, naming the socle's own template or rewrite as the
  fault.
- **A deployment policy is read whole.** The policies of the `release`
  environment are alternatives, so `tag v*` beside `branch main` admits
  that branch; `preflight` looked for the tag rule with `any` and answered
  "limits deployments to tags v*" in both cases — and with `branch *`,
  every branch, too. It named the rule it had found and said nothing of
  the ones it had read past. The whole set is read now: anything beyond
  `tag v*` is a violation naming the `gh api -X DELETE` that removes it,
  and a missing tag rule stays its own distinct fact. The socle writes no
  policy here. The list is read across pages — GitHub answers thirty
  entries by default, and one page named twenty-nine of thirty policies to
  remove — and what the reader did not reach is said, not implied.
  Measured on the ten repositories of the fleet on 2026-09-23, reading
  each environment and its policies only when it has custom ones: nine
  carry `tag v*` alone, and maelys-warden has had an environment with no
  deployment policy at all since 2026-09-01, which is the older `has no
  deployment policy` violation and not this one. No product loses a green
  `preflight` to this rule. maelys-datalog measured the union on a
  fixture; the review of the first implementation found the paging.
- **`preflight` says what it has not measured.** `ready: true` means the
  next tag would not be refused, never that a package comes out of it: it
  reads configuration and builds nothing, and a bootstrap whose packaging
  refuses by design reads `ready: true`, correctly. An adjective cannot
  tell a conformant configuration from a publication that worked, so the
  report ends on the record — the last release of the repository and how
  many artifacts it carried, or that none has published yet — always a
  note, whatever it says. Drafts are not publications and GitHub lists
  them for anyone who may write, so the history is walked page by page
  until one answers a publication: a handful of open drafts made the first
  version say that nothing had ever published. The command's own
  description says the boundary too. What builds is `rehearse`.
  maelys-datalog asked for the distinction.
- **A reading that failed is not an answer, in three more places.** An
  environment GitHub would not describe was reported as an environment
  that does not exist; a policy listing it would not give, as a listing
  without the tag rule; a release history it would not give, as a
  repository that has never published. The lesson of the seventeen
  branches reported unprotected while GitHub was refusing to answer, found
  three times in one review of the two readers above. Each is now a note
  naming what could not be read, and `ready` stays true on one: the
  deployment policy is applied by GitHub when a job asks for the
  environment, not by `preflight`, so a refused reading costs the warning
  and never the gate. A partial reading keeps what it read and concludes
  nothing from what it did not: the policies of the pages that answered
  stay violations when a later page is refused, and a list the reader did
  not finish says that the tag rule is unanswered rather than missing.
- **Impact.** [asks: names-documentation, checkout-script] [writes: nothing] A product that pins
  another Maelys repository **re-adopts**: `scripts/checkout-dependency.sh`
  changes, and a product that moves its socle pin to this version without
  re-adopting reads `check` exit 2 on `scripts/checkout-dependency.sh:
  update` — measured on the reference, 195 observations of 715. Carrying a
  private pin is then its own decision, and its own two lines in `ci.yml`:
  the carry job and `carried_dependencies`. Nothing changes for a product
  that carries nothing, beyond the file `adopt` rewrites. A public repository whose
  prose files name the documentation repository removes the lines
  **before adopting**: `check` refuses them, and `adopt` refuses on a
  violation. Measured on nine main branches: one file each on
  maelys-egress (`examples/README.md`) and maelys-json (`LICENSING.md`),
  none on the seven others. A product that declares `[docs] named` writes
  the repository it names after the word. The fuzzing note reaches the
  three repositories without a harness (agent-cli-spec, maelys-system, the
  pilot); nothing to do unless one of them fuzzes somewhere the conventions
  cannot see. The `before` paragraph changes no output. The deployment
  policy is read whole for every product the socle releases: a repository
  whose `release` environment carries a policy beyond `tag v*` removes it
  before its next cut, and none of the fleet does today — maelys-warden's
  environment carries no policy at all, which 0.60.0 already refuses. The publication
  note reaches every `preflight` and asks nothing.

## 0.60.0 — 2026-09-18

- **The aliases go.** `check (ubuntu-26.04)`, `check (ubuntu-26.04-arm)`
  and `check (macos-15)` stop reporting, as 0.59.0 announced: they carried
  the fleet's branches through the leg rename, and on the day of this cut
  no branch of the fleet required an old name — measured again, not
  assumed. Three jobs fewer on every pull request that calls the shared CI.
  The adoption guard refuses this version on a branch that still requires
  one, and `protect DIR` names the replacement.
- **The Impact line says what a version writes.** `[writes: protect, tap]`
  after the selectors names the commands whose writes on GitHub the version
  changes; `[writes: nothing]` says it was looked at. `adopt` prints it, its
  JSON carries `writes`, and a product that lets such a version mature a
  day, as maelys-http does, reads the marker.
- **`protect` keeps what it read before writing.** Its output carries
  `before`: the classic settings, the contexts each mechanism required.
  Nothing restores what 0.43.0 to 0.57.0 overwrote — nothing had read it —
  but every write from here on leaves its before state in the terminal and
  the logs, for a hand. A record, not a restore command.
- **`check` notes a seeded text that names the documentation repository**
  while `[docs]` is unnamed, and refuses it from 0.61.0, announced:
  `RELEASING.md`, `LICENSING.md`, `SECURITY.md` are written once by the
  socle and then the product's, and 0.59.2's seed had named it for every
  product — a refusal the day the rule arrives would have turned a CI red
  for the socle's own words. Measured on the fleet's main branches: one
  repository carries the line, maelys-json, told the day before.
- **Coming in 0.61.0: that note becomes a refusal.** Remove the name from
  the seeded texts now, or declare `[docs] named` on a private repository.
- **The conventions say when to adopt between releases.** Only when a line
  asks; with two exceptions the line itself says, a version that changes
  what the shared CI runs and a version marked `[writes: …]`. The rule five
  products wrote, held by the socle with them.
- **Impact.** [asks: old-legs, names-documentation] [writes: nothing] A branch that
  still requires an old leg name blocks every pull request once this is
  adopted: `protect DIR` shows it and `protect DIR --apply` replaces it by
  its leg before adopting. A public product whose seeded `LICENSING.md`
  names the documentation repository removes the line before 0.61.0
  refuses it (one measured: maelys-json). Every other product: adopt with
  its next release, or now, for three jobs fewer per pull request.

## 0.59.2 — 2026-09-17

- **The seed and `migrate` name no private repository either.** 0.58.0
  stopped the managed blocks from naming the documentation repository in a
  public product's files, and two neighbours kept doing it: the seeded
  `LICENSING.md` named it under "Documents engaged publicly" in every new
  product (maelys-json found the line adopting), and `migrate` rewrote each
  moved path into `maelys-docs/<product>/...` in every Markdown file, the
  AGENTS.md of public maelys-cli included (maelys-cli#83 removed it). The
  seed names none; `migrate` names the destination only when the product
  declares `[docs] named`, and otherwise leaves the path as it was and
  reports it `BY HAND` with the other files the socle does not rewrite.
  Measured on the fleet's main branches: one repository carries the seeded
  line, maelys-json, and removes it by hand; the seed is written once and
  never rewritten.
- **A scaffold has published nothing: `new` seeds VERSION 0.0.0.** It
  seeded 0.1.0 with a dated entry, and `cut DIR 0.1.0` then refused the
  first release of every new product: "0.1.0 does not come after the
  current version 0.1.0". Found on the pilot repository's first day, at its
  first cut. VERSION says what was published last; the scaffold says 0.0.0
  with its own dated entry, whose text says how the first release is cut.
  `cut`'s refusal now tells a VERSION no tag ever published from one that
  was, and says what to set.
- **Impact.** [asks: nothing] A product already carrying the seeded line
  edits it by hand; `adopt` writes no LICENSING.md that exists. A
  repository created by `new` before this cuts its first release after
  setting VERSION to 0.0.0 with a dated entry, as the pilot did.

## 0.59.1 — 2026-09-17

- **`cut` sets a closed, unmerged pull request aside.** 0.59.0's first
  release pull request was closed after its checks refused, the branch
  deleted and cut again; `cut --tag` then counted the closed one beside the
  merged one and refused to sign, asking to close what was already closed.
- **One reader for what protects a branch.** The classic protection and
  the rulesets were read and parsed at four places — the adoption guard,
  `protect`, `preflight`, the `classic-protection` selector — and each fix
  reached the readers it knew: 0.46.x, 0.51.1, 0.51.2 corrected one each,
  and 0.57.1's fix to one left the guard refusing (0.57.2). `read_protection`
  is the one reader now, `rule_contexts` the one parser of what a ruleset
  requires, and every site reads exactly what it read before, in the same
  order — the recorded API reference holds the call sequences.
- **The initial golden freezes VERSION and CHANGELOG.md too.** The same
  coupling #125 removed from the API reference: after the 0.59.0 cut, 150 of
  its 153 files differed on `0.58.0 -> 0.59.0` and nothing else. The replay
  runs the candidate's code from a copy carrying the recorded version and
  changelog, `baseline/socle/`, written by `--record`.
- **One reader for what GitHub says of a repository.** Its visibility and its
  default branch were read at seven sites — `protect`, `preflight`, the
  adoption guard, `cut`, the two selectors, the migration — with two
  spellings of the fallback branch and two readings of a refusal.
  `read_repository` is the one reader now; every site still reads once,
  where it read before, and the recorded API reference holds the sequences.
- **One reader for `[ci] own` and `[docs] named`.** Three parsers read the
  declaration file for its two early words — `parse_release`, which
  validates them, a copy of the tolerant scan for one word, and
  `declared_word`, the same scan for any — and `[docs] named` was read
  from the file again at every render of the managed block and at every
  preflight. The scan is `declared_word`, read once into the declaration.
- **Impact.** [asks: nothing] Nothing: `cut` runs at the checkout, and the
  readers change no answer.

## 0.59.0 — 2026-09-16

- **Refactoring.** The socle now separates parsing, workflow rendering and
  extracted commands into `bin/maelys_socle/`, beside the executable. One host
  carries the GitHub and process boundary; commands share an explicit context
  for the services still owned by the entry point. The command contract,
  protection settings and generated files are unchanged.
- **Coming in 0.60.0: the leg aliases go.** `check (ubuntu-26.04)`,
  `check (ubuntu-26.04-arm)` and `check (macos-15)` were kept since 0.57.0 so
  that a rename never narrowed a protection; measured on the eight
  repositories of the fleet, no branch requires an old name any more, and
  each alias costs a job per pull request. Announced here, a version early,
  as the conventions ask; `check` says it as a note to every product on the
  shared CI, and the adoption guard would refuse a branch that still required
  one.
- **Impact.** [asks: nothing] No action for a product: the package travels
  with the pinned socle checkout, without a build step or new dependency, and
  the alias removal is an announcement, not a change.

## 0.58.0 — 2026-09-16

- **The damage of the whole-protection write was wider than 0.57.1 said,
  and the socle says so now.** From 0.43.0 to 0.57.0, `protect --apply` PUT
  the socle's shape over any classic protection. maelys-datalog lost its
  linear history and gained a required pull request; the six classic
  protections of the fleet today read exactly that shape. The Impact line of
  0.57.1 is corrected, and `WITHDRAWN` on this repository's main lists
  0.43.0 to 0.57.0 for `protect`.
- **`protect` re-reads what it wrote and fails on any setting that moved
  beyond the checks**, for a classic protection and for a ruleset. The
  property maelys-oci asked for, tested on each setting: after `--apply`,
  nothing but the checks differs from before.
- **The plan names every other setting**: `keeps` for an existing protection,
  and `create` line by line for a branch that has none — which used to receive
  linear history off without a line saying so (maelys-datalog).
- **`protect --apply` refuses from a withdrawn version.** The list is read from
  maelys-release's main; unreadable, it refuses. Suggested by maelys-cli. The
  versions before 0.58.0 do not read it.
- **The managed blocks name no documentation repository by default.**
  maelys-datalog, maelys-egress and maelys-http are public and carried
  `maelys-dev/maelys-docs` in two public files each, under a bullet forbidding
  it. A private repository that wants the name declares `[docs] named`;
  `preflight` refuses that declaration on a public repository. `[docs]
  unnamed`, the 0.57.2 spelling, gets a note that the line can go.
- **`check` refuses a changelog title present twice**, `## Unreleased`
  included: maelys-cli carried five, and `cut` would have met them.
- **A pin nothing since asks anything about is a note, not a failure.**
  maelys-system read FAIL on a pin every Impact line since said asked nothing
  of it; `check` now uses `current`, through the reader `adopt` uses.
- **The sanitizers-twice note names one line per job, and only a Linux job
  building ASan or UBSan.** On maelys-system its seven lines were all false: the
  job's own name, TSan, and the steps of a macOS job.
- **Impact lines gain two selectors named after who is concerned**: `public`
  and `classic-protection`, both read from GitHub and unknown offline. 0.57.2
  named maelys-warden, who asked for `[docs] unnamed`, and maelys-egress, who
  is concerned, read "nothing".
- **Impact.** [asks: public, classic-protection] Public repositories: adopt,
  and AGENTS.md and CLAUDE.md stop naming the private documentation
  repository — prose only. Classic protections: read 0.57.1's corrected line,
  and run `protect` from this tag. Everyone else: nothing.

## 0.57.2 — 2026-09-15

- **A channel declared `reviewer` gets its `ok`.** 0.52.0 promised one for
  `none` and for `reviewer`, and the branch tested `none` alone: a declared
  reviewer received the note telling it to declare reviewer. The test held
  one of the two answers. Found by maelys-datalog on its own line.
- **A superseded Impact line asks nothing, and its instruction is not
  printed.** Adopting 0.57.0 from 0.51.1, maelys-datalog was told "0.54.0,
  0.57.0 ask this product a gesture", and the 0.54.0 line it was sent to read
  says, in bold, to narrow the protection first — the gesture 0.57.0 forbids.
  The replacement is now data, `[superseded-by: 0.57.0]` after the selectors:
  such a line is `-` for a product whose list also holds the version that
  replaces it, prints only "superseded by 0.57.0, below", and carries
  `supersededBy` in the JSON.
- **`adopt --apply` refused agent-cli-spec's 0.57.1 adoption over a job that
  reports on every pull request.** 0.57.1 stopped counting its turned-off
  sanitizers job as run, and the adoption guard, which read the same list,
  then called `check / sanitizers` a context about to vanish. `protect` had
  learned in the same version that a skipped job passes; the guard had not.
  It now counts the fuzz and sanitizers jobs as reporting whatever the call
  says. A defect of 0.57.1, and mine.
- **A custom product that pins receives the checkout scripts.**
  `check-product.yml` calls them whatever publishes the product, and `adopt`
  wrote them only for the socle's own mechanism: maelys-warden, custom with
  `[dependencies] apart`, copied the templates by hand, where nothing would
  see them drift. They are now written and checked for every mechanism but
  `none`, in the conventions verdict when the socle does not release.
- **`[docs] unnamed` takes the documentation repository out of the managed
  blocks.** AGENTS.md and CLAUDE.md are as public as a README in a public
  repository, and the bullet naming maelys-docs broke the rule it states for
  a product bound to be public. Asked by maelys-warden.
- **Impact.** [asks: nothing] agent-cli-spec: adopt again from a checkout at
  v0.57.2, without `--allow-lock`. maelys-warden: adopt to have your checkout
  scripts checked, and declare `[docs] unnamed` if the block must not name
  maelys-docs. A product with a `reviewer` channel: the note becomes an `ok`
  at a pin carrying this. Everyone else: nothing.

## 0.57.1 — 2026-09-15

- **`protect --apply` refused agent-cli-spec's rename over a job that never
  runs there.** Its `ci.yml` says `sanitizer_command: ''   # no compiled code
  here`; the socle read the comment as part of the value, counted a
  sanitizers job among what the call produces, and refused because no merged
  pull request had run it. A trailing YAML comment is now set apart. Found by
  agent-cli-spec, who read the code and named the refusal false; their
  diagnosis pointed at `skipped` runs, and the cause was one line earlier.
- **A job of the socle the call turns off, already required, is kept.** It
  reports as skipped, which passes; dropping it would be `protect` narrowing a
  protection outside a rename.
- **The widening guard refuses only names the write adds.** A context the
  branch already requires blocks nothing new by being written again.
- **`protect --apply` rewrote a whole classic protection to change its
  checks.** It PUT the socle's shape with `strict: false`, and maelys-oci's
  "require branches to be up to date" went from true to false under a plan
  that named three replacements. An existing protection now changes through
  its `required_status_checks` endpoint alone, keeping `strict` and every
  other setting; the full shape is written only where no protection exists.
- **Nothing is written on what GitHub did not answer.** During timeouts,
  maelys-system watched `protect` call its protected main open and propose
  four contexts of seventeen: an unreadable protection counted as none, and
  an observation missing its pull requests as a job nobody runs. The
  protection, the rulesets and every check-run read are now counted; one that
  did not answer is printed `UNREAD`, and `--apply` refuses.
- **`--apply` does not narrow by itself.** A required check the plan leaves
  out — other than an alias retiring for its leg, or a turned-off job kept —
  is printed `DROP`, and written only with `--allow-narrow`.
- **Impact.** [asks: classic-protection] **Corrected in 0.58.0: this line
  understated it.** Every `protect --apply` on a classic protection from
  0.43.0 to 0.57.0 — not 0.57.0 alone, not maelys-oci and maelys-http alone —
  replaced the whole protection with the socle's shape: "up to date before
  merging" off, linear history off, a pull request required with no
  approval, administrators included, conversation resolution required, force
  pushes and deletions off. A product with a classic protection compares
  every setting with what it had and restores what it wants back.
  `protect` runs at the checkout: run it from the latest tag.

## 0.57.0 — 2026-09-15

- **A rename no longer narrows a protection.** `check-product.yml` reports
  the legs' names before 0.54.0 again, as aliases: `check (ubuntu-26.04)`,
  `check (ubuntu-26.04-arm)` and `check (macos-15)`, three jobs of seconds
  that need the matrix and fail unless it succeeded. The order is now adopt,
  merge, `protect --apply`: the adoption removes nothing a branch requires,
  and `protect --apply` replaces each alias by its leg in one write, pair by
  pair in its report. maelys-egress named what the order of 0.54.0 cost: a
  pull request's worth of main requiring less, opened by the gesture an
  agent's guard refuses as a CI bypass, in instructions written for agents.
- An alias cannot follow one leg — a matrix job has one result — so each
  reports all three: red when any leg is red, stricter than the name it
  stands for and never more lenient. It runs under `always()`: a skipped job
  passes a required check, and an alias that did not run would be a green
  light on a cancelled run.
- **`dependencies/maelys-release.pin` is refused only where a workflow
  names the socle.** The rule assumed the `uses:` line without reading it:
  maelys-platform calls the socle from no workflow and pins it to choose the
  socle its program runs across the fleet, and `declarations` told it to
  delete the only source. Without a `uses:` line the pin is a dependency like
  any other. maelys-platform is the one repository of the fleet carrying such
  a pin.
- **`cut` and `check` spell the changelog heading they ask for as the
  changelog spells its entries.** Any separator was accepted and the hint
  always showed an em dash; maelys-cli's entries use a hyphen.
- **The socle documents its own command line.** `docs/cli.md` and
  `docs/cli-contract.json` are generated from `describe` by maelys-cli's
  generator at the pin, through the code that generates a product's, and the
  socle's CI refuses a drift. It had a reference for every product built on
  the framework and none for itself.
- **The socle follows its own conventions, and its CI says so.** `check .`
  on the socle failed: its managed blocks dated from 0.16.0, its tests read
  `../agent-cli-spec` and `../maelys-cli`, and it had no `ci.yml` because its
  CI is its own. The blocks are regenerated; the tests read
  `$MAELYS_DEPENDENCIES_DIR` or fetch at the pin; `maelys-release.conf`
  declares `[dependencies] apart` and the new `[ci] own`, which tells `adopt`
  to write no `ci.yml` and `check` to ask for no call to the shared CI; and
  `check.yml` runs `check .` so it cannot drift again. A reusable workflow is
  no longer searched as the layout of the repository that ships it.
- **Each Impact line names whom it asks a gesture**, in words `adopt`
  evaluates on the product: `[asks: nothing]`, or selectors such as
  `channels`, `pins`, `old-legs`. `adopt` marks each line `ASKS`, `-` or `?`
  for this product and returns `current` in its JSON: true when nothing since
  the pin asks it anything. A product — or maelys-platform — can be current
  in the socle's sense without being on its last version. Asked by maelys-cli,
  which adopted 0.56.0 because it was told to and not because a line asked it.
  Lines from 0.48.0 on carry the marker; older ones are `?`.
- **Impact.** [asks: old-legs] maelys-http, maelys-oci, agent-cli-spec, maelys-datalog,
  maelys-system — still requiring the old names: adopt, merge, then
  `protect . --apply`; do not narrow. Everyone else: three more short jobs on
  each pull request until a later version removes them, announced before; the
  managed block and skill change prose. maelys-platform: its socle pin is an
  `ok` again.

## 0.56.0 — 2026-09-14

- **`[check]` is back, as a workflow of its own.** A leg is a name, a
  platform and a command; `adopt` writes a `legs` job into `ci.yml` calling
  `check-legs.yml`, with the setup and the runner rule of the shared CI, and
  each leg reports as `legs / NAME`. The 0.55.0 candidate put it inside
  `check-product.yml` and was pulled: a skipped matrix job reports under its
  unevaluated name, on every pull request of every product that declared
  nothing. A workflow nobody calls reports nothing. `protect` and the
  adoption guard read the legs from the declaration, so removing a leg from
  `[check]` is refused on a branch that requires it, as a rename is.
  Requested by maelys-git-core.
- **`check` and `adopt` say what each change touches**: `mechanism`,
  `pin` or `prose`, beside the path and in the JSON as `touches`, with a
  count above the plan. maelys-oci read FAILs naming files, with no way short
  of the diff to tell an editorial pass on a block from a fix to the release.
- **`docs/` is sorted on maelys-platform's conditions, character for
  character.** A verified reference — a head naming the check that holds it
  against the code — stays, and prose a README links is named rather than
  counted by `--docs-contract`: `check` is offline and cannot tell whether
  that README is public or whether a site exists. On maelys-cli, `check` and
  `maelys-platform docs` now give the same answer: two verified references,
  five pages held.
- **Impact.** [asks: nothing] A product that declares `[check]`: adopt, merge, then
  `protect --apply`. A product with a verified reference: its note becomes an
  `ok`, at the pinned socle that carries this. Everyone else: nothing; no
  managed text changes.

## 0.55.0 — 2026-09-14

- **The order printed in 0.54.0 was missing a word: merged.** "Narrow,
  adopt, widen" let a product widen before its adoption's pull request
  merged, and between the two the default branch requires names only that
  pull request produces — every other open pull request waits for a check
  that never reports. maelys-json followed the order as written, had nothing
  else open, and said so. `protect --apply` now refuses while no merged pull
  request has run under the names it is about to require, and names the open
  pull requests that will have to merge the default branch. The same order,
  with the merge in it, is in every place that prints it — and in the eight
  fleet threads that received the incomplete version.
- **Verify on every target, package where `[package]` says.** A source
  archive is the same tree everywhere and not the same gzip bytes, so three
  targets packaging it clash at assembly; maelys-http went down to one target
  and lost the replay of its tests at the tag on arm64 and macOS. Every
  target of `[targets]` still runs `verify_command`; packaging, SBOM,
  attestation and upload run only where declared, and a release that
  packages nowhere is refused.
- **`[check]` — legs of a product's own in the shared CI — was written,
  trialled, and pulled before the tag.** A job skipped for want of legs is
  reported by GitHub under its unevaluated name, so every pull request of
  every product that declares none would have carried a skipped check named
  `check / check (${{ matrix.name }})` — harmless to protection, which
  ignores it, and indistinguishable from a breakage to anyone reading it. No
  construction inside that job avoids it. It comes back as a separate
  workflow that only a product declaring `[check]` calls.
- **`cut` refuses an entry that does not name a dependency whose pin moved**
  since the last tag. A patch of maelys-cli moved maelys-json across an ABI
  and a consumer found out by linking; the name now reaches the entry and
  the tag annotation.
- **The managed block and skill carried three false statements**, in the
  texts agents actually read: "public repositories use GitHub-hosted runners
  only" (false since 0.53.0), `cut` "runs as the pinned one" (false always,
  and the sentence that led maelys-oci to conclude a fix to `cut` needed an
  adoption), and nothing at all about the rename order 0.54.0 asks of every
  product. The block now gives the universal rules first, and a product with
  no pin and no formula can stop reading at the first "If this repository".
- **`protect` no longer calls a removed job intermittent**: a context no
  workflow defines any more is "gone", not "1 of 3 pull requests".
- **`preflight` between two releases notes the release instead of failing**
  on the tag `VERSION` already names — it is the one command that reads the
  environment, the gate and the tap credentials, and it is run as a health
  check. `cut` keeps the failure, where an existing tag is a collision.
- A defect of my own, found before any tag: a created `ci.yml` wrote its
  runner lines in another order than the writer that regenerates it, which
  would have drifted any product that declared a runner against its own new
  file. Both paths now go through one writer.
- **Impact.** [asks: nothing] [superseded-by: 0.57.0] Everyone mid-rename: widen only after the adoption is merged —
  `protect --apply` now enforces it. maelys-http: `[package]` lets you verify
  on three targets again. Everyone else: nothing, and the managed blocks
  change prose only.

## 0.54.0 — 2026-09-14

- **The legs of `check-product.yml` are names, not machines.** `check
  (ubuntu-26.04)`, `check (ubuntu-26.04-arm)` and `check (macos-15)` become
  `check (linux)`, `check (linux-arm64)` and `check (macos)`. A check run's
  name is what a branch protection requires by, so a name carrying an
  image's version turned every image upgrade into a fleet-wide lock. The
  image lives in each leg's runner now, where it can change unnoticed by
  anyone's protection. Renamed once; announced in 0.52.0 for 0.53.0, moved
  to 0.54.0 in the open, and honoured here.
- **`protect --without-legs` narrows a branch before the adoption.** A
  required context that nothing produces blocks every merge, so a rename is
  survivable only in one order — narrow, adopt, widen — and until now the
  first step was a hand-written API call. It removes the socle's legs from
  the required list and nothing else; the product's own contexts stay.
- **`protect --apply` writes a ruleset.** A branch protected by a ruleset
  alone had every step of a rename to do by hand, and 0.51.2 refused rather
  than superimpose a classic protection. The ruleset is now updated in
  place, every other rule sent back as it was read, each kept context
  keeping the integration allowed to report it. A ruleset inherited from the
  organisation is refused before anything is sent.
- **`adopt --apply` names the order when it refuses.** It still refuses to
  make a required context disappear, and now says narrow, adopt, widen.
- **Impact.** [asks: old-legs] [superseded-by: 0.57.0] Every product on the shared CI, and it is the one version this
  year that asks something of all of them: **before adopting, run `protect
  . --without-legs --apply`; adopt; then `protect . --apply`.** Skip the
  first and `adopt --apply` refuses. maelys-cli, whose ruleset requires only
  `ci`, has nothing to narrow. A repository whose checks come from an
  organisation ruleset changes it in the organisation's settings, with the
  list `protect` prints.

## 0.53.0 — 2026-09-14

- **`migrate` switched off a signature the operator had asked for.** Two
  commits passed `-c commit.gpgsign=false` and fell back to an address no
  account stands behind, so on a default branch that requires signed commits
  the branch a migration opens could not merge, by construction. And `tap
  --apply` forced the same kind of identity, so a tap commit went out signed
  and was never verified. All three sites now leave the operator's identity
  alone — a clone inherits it — and name a machine identity only where git
  has none. The first cut of this fix found two of the three; a test now
  holds that a machine identity is written in one place.
- **What the socle may move is what the socle put there.** A checkout it
  clones carries a key in its own `.git/config`; without it, detached, clean
  and from the right remote is indistinguishable from a working copy a build
  script left detached for an afternoon — and one did, twice in two days, on
  a repository three products pin. Under the socle's own root the location
  is proof and the key is written in place, so nothing has to be deleted; a
  root the operator chose needs the key. And `--directory` is refused when it
  is the product's own parent, which is where the fleet's working copies live.
- **One runner rule, where the socle had three.** A declared runner is
  honoured wherever only a writer can start the workflow; where a pull
  request can start it, a public repository gets the hosted value whatever
  it declares. `check-product.yml` is the only file a pull request reaches.
  This document said "public repositories use GitHub-hosted runners only",
  which `[targets]` had contradicted since 0.24.0, and `tap.yml` carried the
  pull-request guard on a workflow no pull request reaches.
- **The five jobs that could not follow a declaration now do.** `verify` and
  `publish` of `release.yml`, and the three jobs of `channel.yml`. `verify`
  checks the product out *before* it verifies anything, so a private
  repository that forbids hosted runners was stopped there, before its first
  build — and `adopt` never wrote the runner inputs `release.yml` has
  offered since 0.24.0, which made them unreachable. Reported by
  maelys-warden.
- **A pin is held to its tag.** Line 1 naming a tag that does not point at
  line 2 is a violation — a published tag never moves, so one of the two is
  wrong — and a commit carrying no tag at all is a note: a rewritten branch
  takes it with it, and the pin then resolves nowhere. maelys-git-core has a
  repository that no longer configures for exactly that reason. Read from
  the checkout in hand, so it stays offline.
- **Two series of one repository in one graph is a refusal.** A different
  commit of the same series stays a note, as before; two series mean a build
  links one while its own dependency was built against the other. The socle
  knows the series, never the ABI, and says so.
- **The socle is materialised like any other dependency**, under the same
  root, from the `uses:` line — never a pin, and `dependencies/maelys-release.pin`
  is refused. The neighbour search knows the name under its own variable. I
  refused this proposal once, arguing an asymmetry that does not exist:
  `check-product.yml` has cloned the socle at the pinned commit into
  `$RUNNER_TEMP` since 0.41.0. Reported by maelys-oci, twice.
- **Three sentences the conventions were missing.** An adoption does not
  have to be published — one product made eight of its twenty-two releases
  carry nothing else, then measured the cost and found it in its own
  coupling rather than in the socle's cadence. A managed block belongs to
  the repository that writes it, and each verifies its own. A product that
  names programs runs the conformance kit inside its own check; maelys-egress
  already does, in twenty lines of Makefile.
- **The leg rename moves from 0.53.0 to 0.54.0**, in the open, because this
  version carries five other things and two matrix changes in one release
  would be two rounds of branch protection for every product.
- **Impact.** [asks: nothing] Everyone: nothing to do, and one thing to know — the neighbour
  search now names `../maelys-release`, so a Makefile that reads it gets a
  note. Private repositories forbidding hosted runners: `[runners]` now
  reaches every job of a release. Products with pinned dependencies: a pin
  that is not a tag's commit gets a note, and two series of one repository
  in your graph is now refused by `dependencies`.

## 0.52.0 — 2026-09-14

- **A rule that will become a violation is announced a version early.** A
  product adopts on Tuesday, conformant, and is in violation on Wednesday
  for something nobody told it was coming: that is the cadence complaint at
  its sharpest. `check` now carries a note for each announced change that
  reaches this product, naming the version it bites in and what to do before
  then. The socle's own tests refuse to let an announcement outlive the
  version meant to honour it — an entry still standing when that version
  ships fails the suite until the rule is written or the date is moved, in
  the open. What a test cannot hold is whether the rule shipped *as*
  announced; that half stays a matter of writing the line honestly, and is
  said so rather than claimed.
- **The first announcement is the leg rename.** `check (ubuntu-26.04)`,
  `check (ubuntu-26.04-arm)` and `check (macos-15)` become `check (linux)`,
  `check (linux-arm64)` and `check (macos)`, so that a leg's name stops
  carrying the version of a machine. Every product on the shared CI is told
  now, with the order its branch protection has to follow.
- **The mechanism caught its author within the hour.** The announcement was
  first written for 0.52.0 — this version — and the test refused it as soon
  as `cut` would have written that number into `VERSION`: *0.52.0 is
  announced and has shipped: write the rule or move the date*. The date
  moved to 0.53.0, here, where anyone can see it move.
- **A channel says whether it asks for an approval of its own**, as a third
  word in its line: `npm github-packages none`. Absent, it is the release's
  environment — which every channel had, and none had chosen. Measured on
  one product's release: the release job at 10:05, the channel job at 14:04,
  four hours later on the same tag, because a channel's deployment only
  becomes pending once the release workflow has finished.
- **And the empty environment was measured, not believed.** `channel.yml`
  runs for a single product in the fleet, so a guess about what GitHub does
  with an empty `environment:` would have been found out at somebody's
  release. A throwaway workflow on a branch answered it: the job started at
  once, left no pending deployment, and created no environment.
- **Impact.** [asks: nothing] [superseded-by: 0.57.0] Products on the shared CI: read the coming note — the leg
  rename changes every required context, and the order is narrow, adopt,
  widen. Products with a channel: say `none` or `reviewer` in its line, and
  the note becomes an `ok`; saying nothing keeps today's behaviour. Everyone
  else: nothing.

## 0.51.2 — 2026-09-14

- **`protect` read one protection mechanism of two, and it is the command
  whose whole subject is what a branch requires.** It told a
  ruleset-protected repository that its default branch was **not
  protected**, and proposed to add three contexts the ruleset already
  required. A branch is protected by the classic protection, by a ruleset,
  or by both, and GitHub applies them in union.
- **And `--apply` now refuses on a branch whose ruleset carries the socle's
  contexts.** This command writes the classic protection; on a ruled branch
  that is a second mechanism superimposed on the first, two places to keep
  true, and a ruleset still naming the old contexts after the next rename.
  Reported by agent-cli-spec, who worked it out from the output and asked
  before running it.
- Third time this socle has learned that a ruleset is a protection:
  `preflight` in 0.46.x, after telling seventeen repositories they were
  open; the adoption guard in 0.51.1; and now the command that should have
  known first. The lesson each time was the same and the code was in a new
  place each time.
- **Impact.** [asks: nothing] Repositories protected by a ruleset: `protect` now reports
  what you actually require, and refuses `--apply` instead of giving you a
  second protection to maintain. Everyone else: the report names which
  mechanism protects the branch. Nothing to adopt — `protect` runs at the
  checkout, not at the pinned socle.

## 0.51.1 — 2026-09-14

- **The guard that keeps a rename from locking a branch read one endpoint of
  two.** A repository is protected by the classic branch protection, by a
  ruleset, or by both, and `vanishing_contexts` read only the first — so
  agent-cli-spec, which requires the three socle legs through a ruleset and
  has no classic protection at all, looked unprotected and would have been
  locked by the very adoption this guard exists to refuse. `branch_protection`
  has read both since it told seventeen repositories they were open; the
  guard written yesterday made the same mistake in a new place.
- Found while listing what each repository of the fleet actually requires,
  for the plan of that rename. The plan's first measurement was the bug.
- **Impact.** [asks: nothing] Nobody: `adopt` refuses in one more case than it did, which is
  a case where it should always have refused.

## 0.51.0 — 2026-09-14

- **`adopt` refuses to make a required check disappear.** A branch requires
  a check by name, the socle generates the workflow whose jobs carry those
  names, and nothing else in the chain sees the two together: a leg renamed
  by an adoption leaves the branch waiting for a report that never comes,
  the adoption's own pull request first. 0.41.0 came within one trial of
  doing that to ten repositories. `--apply` reads the protection, names the
  contexts that would vanish and points at `protect --apply`; `--allow-lock`
  proceeds anyway. Silent when GitHub cannot be asked.
- **A product behind its socle is told what the upgrade would write.** That
  branch answered one sentence and no file, so an editorial pass on a
  managed block and a fix to the release mechanism read identically. The
  plan is shown beside the verdict with its diffs, counted as no violation —
  a product is conformant to the socle it pins — and one line says how many
  versions separate the two and which command explains them.
- **`[runners]` takes `linux-x86_64` and `linux-arm64`**, beside `macos`.
  `check-product.yml` had its two Linux legs written into the matrix, and
  its fuzz and sanitizers jobs hard-wired to a hosted runner, so a private
  repository whose maintainer forbids hosted runners could not adopt the
  shared CI at all. No check name changes: the leg is `ubuntu-26.04`, which
  is a name and not a machine. Nothing exercises the non-default path today
  — the fleet has one self-hosted runner registered, macOS, offline — and
  the change is behaviour-preserving by construction: an undeclared leg and
  a public repository both resolve to the default the matrix held.
- **The note that sends prose to `maelys-docs` says that the destination is
  private.** A public product whose README links a document was being told
  to move it where its readers cannot follow. 0.28.1 fixed what the socle
  *writes* into a README; this fixes what it *advises*.
- `check` counted "asan" inside "pleasant": the sanitizer names are matched
  as words now. And a file that reads the root through `${{ env.VAR }}` or a
  YAML `VAR:` was not counted as reading it.
- `cut --tag` says when the merge commit holds the same tree as the pull
  request — and waits anyway. The rule is the checks on that exact commit,
  and at equal trees the event, the signature and the ancestry still differ;
  what the equality buys is a reader who knows the wait is confirming.
- **`cut` says which socle is doing the cutting.** It is the one command
  that does not relocate to the socle a product pins: it runs on an
  operator's machine and never in a workflow, so the pin governs what GitHub
  runs and nothing else. A product asked whether a fix to `cut` could reach
  it only through an adoption — it cannot, and the command now says so on
  its first line instead of leaving it to be inferred.
- **And `cut --tag` looks for a pending approval whatever the product
  declares.** The guard was "`[gate] reviewer` or a channel", and this
  repository declares neither — so the socle cutting its own releases never
  ran that line, which is exactly how a reader that could not work shipped
  and was tagged in 0.50.0. Nothing exercises `cut --tag` but a real
  release; the socle makes one most days, and now it exercises this.
- Reported by maelys-oci, maelys-warden and maelys-platform.
- **Impact.** [asks: nothing] Private repositories with self-hosted Linux runners: declare
  `[runners] linux-x86_64` and `linux-arm64`. Everyone adopting: `adopt
  --apply` may now refuse, which means it found a lock — run `protect .
  --apply` first. Everyone else: nothing.

## 0.50.1 — 2026-09-13

- **`cut --tag` could never name an approval.** `actions/runs` answers an
  object, `{total_count, workflow_runs}`, and the reader used hands back an
  empty list for anything that is not a list — so the loop never ran, on any
  repository, while the changelog of 0.50.0 said the command named the
  pending deployment and the line that answers it. `cut` reads the same
  endpoint correctly ten lines above. The test was green because it stubbed
  the shape I had imagined; it now asserts which reader each endpoint goes
  through, and the other test uses the shape GitHub sends.
- **`adopt --apply` handed back no Impact line at all.** `plan(..., apply)`
  rewrites `release.yml`, and the pin was read after it — so the socle this
  run installs was compared with itself. The lines existed only in the plan,
  which is not the mode the product that asked for them uses. The pin is now
  read before anything is written.
- **The entries from 0.34.0 on carry an Impact line**, written after the
  fact. The rule began at 0.49.0, and the products behind were three to
  seventeen versions back: the line that answers "must I open a pull
  request?" answered nothing for exactly the people who had asked. A
  repository pinning v0.33.0 now reads twenty-two lines instead of
  seventy-six entries.
- An empty list of Impact lines said four things at once — nothing to do, no
  pin, a pin with no tag, no changelog — and now says which.
- The note about an unbuilt reference credited `[build]` with a directory
  `CLI_REFERENCE_BUILD` had named, and the worktree refusal still said the
  rehearsal copies the working tree, which it stopped doing in 0.50.0.
- The two defects are mine and were two hours old. Found by a reviewer
  reading the diff of a version that had already been tagged, which is why
  this is 0.50.1 and not a moved tag.
- **Impact.** [asks: nothing] Nobody: a released tag is never moved, and nothing here
  changes a managed file. Products wanting the Impact lines: they work in
  `--apply` from this version, and they now cover every version since
  0.34.0.

## 0.50.0 — 2026-09-13

- **Naming the managed script is not calling it.** The sibling search of
  0.48.0 matched the name anywhere, so maelys-oci's source policy — which
  exempts `checkout-dependency.sh` by name, in a Python tuple — read as a
  job cloning a pin. A call clones one, so what follows the script is now a
  pin's name or a shell expansion. The first fix considered, "a separator
  before and a word after", would have traded that line for a Makefile
  comment in the same repository: found by measuring it before writing it.
- **And naming the root is not reading it.** The exemption for a file that
  has been through the migration was satisfied by any mention of
  `MAELYS_DEPENDENCIES_DIR`, including a comment — one product's `ci.yml`
  says what the variable means, and that sentence alone was exempting the
  three real calls beneath it. A sigil, a bracket or an assignment is a use;
  the bare word in prose is not. Measured on five trees: ten lines in four
  files at the commit that had the defect, nothing anywhere else.
- **An unprotected default branch is a violation when `[commit]
  signed-on-default-branch` is declared**, and a note otherwise. That
  declaration asks the release to check the commit landed on a branch whose
  rules apply; on an open branch there are none, and the check proves what
  the tag already proved. A refusal to say stays a note: GitHub declining to
  answer is not an open branch.
- **`[build]` of `docs/cli.reference` takes as many lines as the product has
  trees**, and the socle uses the first that holds the programs — not the
  first that exists, since a machine may carry a cross-compiled tree it
  cannot run. A per-platform build tree made "the generator did not run
  here" certain on every machine but one, which is a note that stops being
  read. No pattern language: a glob would make the answer depend on what
  happens to have been built. When none holds the programs, the note names
  every directory it tried.
- **`check` says when a product sanitizes twice.** `sanitizer_command` is
  opt-out, so a call that leaves it alone turns the socle's job on beside
  the product's own, and the same instrumented tree is built twice on every
  pull request. A note: the product's job may cover more, or less. It finds
  maelys-json's `make asan` and `make ubsan`, and is silent on the four
  other products measured.
- **`CC` and `CXX` are in the job's environment**, said beside
  `sanitizer_command` and `fuzz_command`: every command of an `a && b` gets
  clang, while the appended `CC=clang CXX=clang++` is a make override that
  reaches only the last. Reading the YAML without measuring had declared two
  green products broken.
- **A rehearsal rehearses the tree CI would check out**: a clone plus the
  uncommitted changes to tracked files, not the directory whole. `cp -a`
  dragged `build/` and everything `.gitignore` excludes across the mount, so
  the object rehearsed was not the object the build job builds. Untracked
  files are left behind, as CI leaves them, and the log says how many.
- **`cut --tag` names the approval the tag is waiting on**, with the `gh api`
  line that answers it, and says that a channel asks for its own once the
  release workflow has finished. Measured on one release: the release job
  ran at 10:05 and the channel job at 14:04, four hours later on the same
  tag — the gate doing its work, read as an approval GitHub had lost.
- **`adopt` hands back the Impact lines** of the socle versions between the
  one a product pins and the one running: no filter of the socle's
  invention, the line was written by hand by whoever wrote the change.
- **The conventions said a self-hosted runner is "never on `pull_request`"**
  while 0.41.0 had put one there, on a private repository, two days earlier.
  The guard is not the event but who can open a pull request.
- Two smaller things found on the way: a channel's publish script was
  handed the markers of the channels that published before it, in the
  `dist/` it reads; and the reader of an input's default scanned a fixed
  twelve lines, so a description that grew by a paragraph would have pushed
  `default:` out of sight — silently, since "no default" and "did not look
  far enough" were the same answer.
- Reported by maelys-oci, maelys-platform and Fable, who read for one of
  these and found three others.
- **Impact.** [asks: cli-reference, signed-on-default-branch] Products with a `docs/cli.reference` and a per-platform build
  tree: declare every directory. Products declaring `[commit]
  signed-on-default-branch` on an unprotected branch: protect it, or declare
  `[commit] signed` — `preflight` now refuses. Products with a sanitizers
  job of their own: a note, and nothing to do unless you want the socle's
  off. Everyone else: nothing.

## 0.49.1 — 2026-09-13

- **A replay of a release moved the channel markers it should not have
  touched.** `publish` redrafts the release and deletes every asset of a
  former attempt before uploading again, and `channel-*.json` was among
  them; `record` then wrote a second marker carrying the date and the run of
  the replay, for a publication that had happened hours earlier and that the
  replay did not repeat — `publish_command` exits 0 without republishing.
  The conventions have promised since 0.32.0 a marker written once and never
  rewritten. The deletion now spares the markers, and `record` leaves one
  that is already there instead of overwriting it — never with `--clobber`,
  which would move the date in silence.
- **`said` covers the marker job too**, and tells the two facts apart: a
  channel that did not publish, and one that published without the release
  carrying a marker for it. Saying the first when the second happened would
  describe a registry that holds this version as one that does not, on a
  public page.
- Reported as a red `record` on a name already taken, which cannot happen —
  the deletion comes first. Found by reading for that and meeting this.
- **Impact.** [asks: nothing] Nobody: workflows only, and a product that stays on its pin
  stays conformant. Products with a channel get it at their next adoption.

## 0.49.0 — 2026-09-13

- **The advice about a Homebrew renderer recognised two of the three
  renderers that exist.** 0.48.0 made it conditional on the tag's source
  archive; maelys-http publishes its own tarball as a release asset and
  hashes that, so its script names `releases/download` and kept a note
  saying the opposite of what it does. The socle now reads
  `archive/refs/tags`, `releases/download` and `gh release download`. Two of
  three recognised is not a recogniser.
- **And the note says what it does not know instead of asserting.** It read
  "renders on macOS while the release was built on Linux" — a fact about the
  product, and false for all three: every renderer of the fleet downloads
  before hashing. It was relayed to one of those products as a finding worth
  more than a note, and that session corrected the relay. A check that
  cannot know must not assert. Reported by maelys-platform, which is the
  only session that can see the whole population.
- **A channel marker says four things about a registry and nothing else**:
  `registry`, `package`, `version`, `dist_tag`, as strings. Without a fixed
  list `rehearse --channel` compares what the script chose to write with
  what the release carries — a product compared with itself, which proves
  nothing common; one product removed a field of its own to make its
  rehearsal agree. Anything else is dropped and named in the run and in the
  rehearsal, never refused: the publication has already happened when this
  is read, and a refusal would leave a registry holding a version and a
  release saying nothing about it.
- **The socle's fields are composed last**, so they cannot be overwritten.
  The jq expression put the record after them, and a record naming `tag`
  rewrote the tag of the release it was attached to.
- **`preflight` says which package a channel publishes into, and whether
  anyone can install it.** A package's visibility is its own and does not
  follow the repository's: it starts private and stays private when the
  repository goes public. A product published eleven versions into one
  nobody outside the organisation could install, with every job green — the
  release says published, the registry holds it, and an install from outside
  answers 404. A note, never a violation: a private package is a legitimate
  choice, and what was missing is that nobody was told which one they had.
- **Every entry of this changelog now ends with its impact on a product.**
  Twenty-four versions in three days, and one product opened seven adoption
  pull requests — each a CI run and a merge — for a mechanism it had used
  twice, because nothing said in ten seconds which versions reached it. Half
  of them rewrote prose and nothing else. The socle's own tests hold the
  rule from this version on.
- **Impact.** [asks: channels] Products with a channel: re-adopt, then read `preflight` — the
  marker of the next publication keeps four fields and drops the rest.
  Products with a `scripts/render-homebrew-formula.sh`: nothing to do, a
  note becomes an `ok`. Everyone else: nothing.

## 0.48.0 — 2026-09-13

- **The search for a build that reaches next door reads every tracked file,
  not `ci.yml` alone.** 0.45.0 named the fifteen lines of one workflow to
  maelys-egress and left four other files silent: an image cloning each pin
  to a path of its own and exporting none of them, two scripts carrying
  `${MAELYS_SYSTEM_DIR:-$root/../maelys-system}`, and a fourth found only
  after a second red round — in the line directly below the one just fixed.
  Three red CI rounds, the first on five jobs. `check` now searches the
  product's tracked files for `../NAME` of every pin and for a call of the
  one-pin script. Measured at both ends: ten lines in four files at the
  commit before those fixes, nothing after them.
- **A file that names `MAELYS_DEPENDENCIES_DIR` is left alone**, with
  Markdown and the declaration file: it has been through the migration and
  what it still says about a sibling is prose about it. The exception is the
  line naming both, which is a fallback kept beside a root already read —
  the fallback nobody ever sees taken, and the whole reason the ambient
  default went. Without that exemption the rule would have carried two
  permanent notes on maelys-http, which is migrated and correct; with it,
  none. Notes throughout, never violations: a false positive failing a CI at
  the adoption would cost more than this rule finds.
- **`check`'s text says which lines drifted and which command writes them.**
  The diff was computed either way and the JSON has carried it all along;
  the text printed `update` and a path, and threw the rest. The order that
  produces that state is the natural one — adopt, read what the socle
  advises, declare it — and the declaration changes what the generated files
  must hold, so it ends on a `FAIL` naming a file and nothing in it. Fourth
  instance of the defect 0.46.0 corrected three times, this one on the path
  everybody reads.
- **The advice about a Homebrew renderer looks before it speaks.** It was
  added the moment an executable `scripts/render-homebrew-formula.sh`
  existed, without reading a line of it, and the product it reached first
  downloads the tag's published archive and hashes that — exactly what it
  recommends — and went looking for what it had done wrong. A renderer
  naming `archive/refs/tags`, the URL the socle's own tap downloads, gets an
  `ok`; otherwise the note now says what was looked for. The evidence can
  only silence the note, never raise a violation.
- The `ok` line for `[dependencies] apart` said "the build reads
  $MAELYS_DEPENDENCIES_DIR". It said it two lines above the `release.yml`
  that still cloned siblings, in the exact state above.
- All three reported by maelys-egress, from an adoption that cost them three
  rounds of CI and found four of their files. Their count was three: the
  search found the fourth.
- **Impact.** [asks: nothing] Everyone with `[dependencies] apart`: a note per tracked line that still reads a sibling, at your next adoption. Nobody else.

## 0.47.0 — 2026-09-13

- **`preflight` says whether the tap jobs will hold their credentials, before
  there is a tag to say it about.** A repository that declares a formula and
  does not see `HOMEBREW_TAP_TOKEN` is a violation — the tap would render,
  lint and push nothing, on a green run; one that does not see
  `HOMEBREW_TAP_SIGNING_KEY` is a note, since the tap still publishes, with
  an unsigned commit. 0.46.0 made the job say it afterwards, on the release
  page; this says it beforehand.
- **Read from the repository's side and never the organisation's.** Listing
  the repositories a secret is shared with needs an organisation
  administrator; listing the secrets *this repository can see* needs what
  `preflight` already has, and the two answer the same question from
  opposite ends. Only one end is always available, and it is also the end
  the job will be standing at: a repository that cannot see a secret is,
  from the only point of view that matters, a repository without it. The
  objection that this needed an admin token was mine, and it was wrong.
- `LICENSING.md` said "the documents and **script** under
  `share/templates/`", singular, because there was one. There are two since
  0.45.0, and a document this repository engages publicly has to name what it
  covers.
- **A second managed file costs a product one line**, where its own source
  policy names the first: four repositories exempt
  `scripts/checkout-dependency.sh` by name from a check that requires an SPDX
  header of every script, and a socle-owned file carries none.
  `checkout-dependencies.sh` is not in those lists, so the pull request that
  adopts adds it there. The socle cannot write that line — the check is the
  product's — and `docs/conventions.md` now says so. Found by the trial of
  this version, on the product whose check is strictest, which is the only
  way it could have been found.
- Reported by maelys-http, who paid a full replay on four macOS runners for
  an organisation secret whose list of repositories still named the archived
  one theirs had been renamed from. **No product on the socle's mechanism was
  exposed when this was written**: it exists so the next rename does not cost
  what the last one did.
- **Impact.** Products declaring a Homebrew formula: `preflight` refuses if the repository cannot see `HOMEBREW_TAP_TOKEN`. Everyone adopting: add `scripts/checkout-dependencies.sh` to your source policy's exemptions if it names the singular by name.

## 0.46.1 — 2026-09-13

- **The channel marker carries what the script recorded, and has not since
  0.32.0.** `channel.yml` guarded the step with
  `hashFiles(format('{0}/channel-record.json', runner.temp))`, and `hashFiles`
  only sees `GITHUB_WORKSPACE`: `runner.temp` is outside it, so the condition
  was empty for every product, every time. The step never ran, the marker was
  composed without a single recorded field, and the feature the 0.32.0 entry
  describes never worked. The shell decides now. It was found by
  `rehearse --channel`, which compares a composed marker with an attached one
  and reported a disagreement on each recorded field — the one thing that
  reads both, doing the only job it could do.
- **`protect --apply` writes what it reported.** It wrote `seen`, the
  intersection observed across recent pull requests, while the report showed
  `proposed`, which is that plus the socle's computed legs. Right after an
  adoption that renames a leg, `--apply` would have required the old name
  still present in older pull requests: the lock 0.43.0 was written to
  prevent, in the command written to prevent it. No test read the body that
  was sent; one does now.
- **`docs/conventions.md` recommended a dry run that cannot succeed.** Since
  0.45.0 it told a publish script to take its real path under `npm publish
  --dry-run`; npm checks the versions the registry already holds *before* it
  skips the write, so against a published tag — the only kind `rehearse
  --channel` accepts — it always refuses. A script that reads that refusal as
  a pass decides on the text of an error message, which is what the rehearsal
  exists to avoid. The page now says what the dry run may and may not do, and
  names `npm pack` and `npm view` instead. Reported by maelys-datalog, whose
  script was reading the refusal as a pass because this page told it to.
- **Impact.** Products with a channel: re-adopt to get a marker that carries what your script records — it has carried nothing since 0.32.0. Everyone else: nothing.

## 0.46.0 — 2026-09-13

- **A tap that pushes nothing no longer looks like one that did.** Without
  credentials the publish job renders, lints and reports — which the
  conventions have always said — but it reported with a `::notice::`, which
  does not reach a run's summary, and the release page said nothing at all.
  A product read two green publish jobs of its own release, pushed nothing,
  and paid a full replay on four macOS runners to find out; the cause was an
  organisation secret scoped to selected repositories whose list still named
  its archived repository. The job now warns, and writes on the release that
  the tap was not updated, with the same rule against saying it twice as a
  channel that does not publish. 0.42.0 built that mechanism for channels and
  did not apply it here.
- **`[commit]` makes `commit_verification` reachable.** The workflow had
  offered the input since 0.21.0, `release_workflow()` never rendered it, and
  no section declared it: `none` was the only value a product could reach
  while `docs/conventions.md` described it as "what every product has today"
  — true, and reading as a choice. The section takes `signed` or
  `signed-on-default-branch`; absent, the release asks neither, so nothing
  changes for a product that says nothing.
- **`verify_command` says that `cut` replays it, on the default branch,
  where the tag of that release does not exist yet.** The rule was written at
  `cut`'s description and read at `verify_command`'s, four hundred lines
  away, which said only that the workflow runs it before packaging. A script
  that asks git for the tag pointing at HEAD finds a previous release and
  fails at the first cut.
- **A custom `render_command` is told it runs on macOS after a Linux build.**
  The socle's own path downloads the tag's archive and hashes what a user
  downloads; one that rebuilds it locally hashes what that runner produced,
  and `git archive | gzip` is not byte for byte the same across platforms, so
  the formula names a digest no downloader reproduces. Said beside the input
  and by `check` to any product that declares one.
- All four reported by maelys-http, from two releases that cost them a replay
  each. Three were the same defect in different clothes: the socle knew
  something and put it where nobody was looking.
- **Impact.** Products with a tap or a custom `render_command`: re-adopt. Products wanting `commit_verification`: declare `[commit]`, now that it is reachable. Everyone else: nothing.

## 0.45.0 — 2026-09-13

- **A product says where its build reads its pinned dependencies, and the
  socle gives the path instead of the build assuming a sibling.**
  `[dependencies] apart` in the declaration file; the socle then materialises
  the pins away from the product and exports `MAELYS_DEPENDENCIES_DIR`, in
  all three places it clones — `check-product.yml`, the
  `dependency_checkout` of `release.yml`, and the rehearsal's container.
  `../NAME` names nothing there any more, so a build that still assumes a
  sibling fails with the product's own message rather than by silently
  reading whatever sits beside it.
- **Why the ambient default had to go.** Thirteen `?= ../NAME` across five
  repositories, **not one place requiring the variable**, and ten
  hand-written checks that the path holds the pinned commit — near one per
  default, which is the fleet already paying in test code for the
  convenience. `../maelys-json` cannot be told apart from the working copy of
  somebody who develops maelys-json too, and beside the product is where both
  sit: maelys-egress lost four `make check` runs in a day to it.
- **One word, not a variable per dependency.** Every Makefile of the fleet
  reads `<root>/<name>` and nothing else, and the names differ for the same
  dependency — `SYSTEM_DIR` here, `MAELYS_SYSTEM_DIR` there — so a
  declaration naming them would be a second list to keep true with the
  Makefile and with `ci.yml`, for nothing the root does not give. The first
  draft of this change declared them one by one and also passed them as a
  workflow input, which was the mistake 0.6.0 had already corrected: the job
  reads the product's declarations itself.
- **Pins without the declaration are a violation, and that is safe.** `check`
  runs in CI at the socle a product pins, so the rule bites at the adoption
  of this socle and nowhere else — the pull request that adopts carries the
  Makefile with it, which is the only moment the two can move together. The
  first draft made it a warning on the grounds that a violation would turn
  the fleet red; that was false, and `valid()` accepts a warning anyway, so
  the warning would have blocked nothing at all.
- The ten checks that a path holds the pinned commit **stay**. A path says
  where, not what: they verify `VERSION` against the tag, an ABI number, a
  contract string, the agreement between two pins, and they are the one
  defence against a declaration that is wrong. Proposing to delete them was
  the third error of the first draft.
- **`scripts/checkout-dependencies.sh DESTINATION` is the second managed
  clone script**, beside the singular it calls once per pin: every
  `dependencies/*.pin` under that root, and one line on stdout,
  `MAELYS_DEPENDENCIES_DIR=<absolute path>`, for a shell to take whole. A job
  of the product that builds runs it in place of the one to three clone lines
  it ran before — the `ci.yml` of maelys-egress went from **fifteen** clone
  calls to **five**. The destination is given and never chosen: a script that
  picked one would be the ambient default again, one level down.
- **The trial found what the design was missing, and it was not small.** The
  socle gave the root in its own three places and the six jobs maelys-egress
  owns failed on the build's own message, because a variable in `$GITHUB_ENV`
  reaches no other job: each runs on another machine, where a path of the
  socle's runner names nothing. Zero lines in a product's jobs is not a
  design choice that was rejected, it is impossible — the clones have to
  happen on each runner. `check` now names a job that still clones beside the
  product, so the next product reads it before pushing rather than from six
  red jobs after.
- That finding is a **note** and not a warning, and the difference is not
  cosmetic: `check` counts a warning among its violations and exits 2 while
  `adopt` proceeds — a product adopting and going red, which is the worst
  pairing of the two. A second red would also say nothing new, since a job
  that clones beside itself already fails on its own.
- The rule is read after the declaration file and not beside the pins, which
  are read first. A rule placed there sees a declaration that has not been
  parsed yet — the same misplacement as the tap drift check of 0.42.0, twice
  in one day, and a test now holds the placement.
- **Impact.** Everyone with pins: **required**. Declare `[dependencies] apart`, take the second managed script, and give your build the root — the ambient `?= ../NAME` is gone and a build that assumes a sibling now fails with your own message.

## 0.44.0 — 2026-09-12

- **`maelys-release dependencies DIR [--apply]` materialises a product's
  pins apart from its working copies.** `scripts/checkout-dependency.sh`
  clones next to the product and refuses an existing destination, and next
  to the product is where the working copies of somebody who develops the
  dependencies too already live: the step the conventions describe cannot
  work for them, by construction. maelys-egress counted four `make check`
  failures in one day with no file of the product at fault. Every pin is
  cloned or refreshed at its commit in one flat directory,
  `~/.cache/maelys-release/dependencies/<product>/` by default — flat so a
  dependency's own `../NAME` resolves, per product because maelys-warden
  pins maelys-json `v0.1.0` where maelys-oci pins `v0.2.0` and both are
  green.
- **It refuses rather than resets, and never deletes.** What is detached and
  unmodified is refreshed, since a fetch and a checkout lose nothing there.
  A branch, a tracked change, a symbolic link, a clone of another
  repository: refused before anything is written, because the day this was
  reported one sibling carried another session's uncommitted work and
  another had been moved back by hand, and a command that reset either would
  have destroyed the first and silently corrected the second.
- **The product's pins, and nothing below them.** `check-product.yml` clones
  the pins of the product it builds and no dependency's, so a directory
  holding more would let a build pass locally that CI refuses, hiding a
  missing pin exactly where CI shows it. The transitive closure was the
  design this started from and it was the wrong one: when a build needs what
  a dependency pins, the product pins it, as maelys-oci pins maelys-json for
  the maelys-cli it builds. What a materialised dependency pins is read and
  noted, never materialised and never refused.
- **A disagreement between a product's pin and a dependency's own is noted
  and changes nothing.** What is on disk is the product's pin, which is what
  CI clones, so a build here and a build there fail and pass together. That
  property is what makes the design right, not the fact that the fleet
  happens to agree today: it holds under disagreement, which is the state
  every product is in between one adoption and the next.
- **`repository_checks` takes the declaration and not a handful of its
  fields.** It took four, three with a default, and `cut` passed two: every
  product with a formula in the tap was told under `cut` that nothing
  declared it, **with the remedy inverted**, at the moment the operator was
  cutting a release — and the SBOM note went missing there too. An optional
  parameter is a way for a caller to lose something quietly; a declaration
  cannot be passed by halves. A test holds every call site to it. Reported by
  maelys-http, who met the note while cutting.
- `parse_pin` reads one pin for both `check` and this command, so a second
  reading cannot drift from the first. `cache_root` and `git_base` name the
  two conventions the socle already had in two places.
- **Impact.** Nobody: a new command, `dependencies DIR --apply`, which materialises your pins apart from your working copies. Use it when you want it.

## 0.43.0 — 2026-09-12

- **`maelys-release protect DIR [--apply]` derives what a default branch
  should require instead of it being typed.** A branch protection requires a
  check by its name, and those names are the socle's jobs prefixed by the job
  that calls them. Typed by hand, a required context is a copy of what some
  pin produced on the day somebody looked: when the socle renames a leg,
  every context naming the old one waits for a run that never starts, and the
  branch locks with no warning until a pull request refuses to merge. 0.41.0
  came within one adoption of doing exactly that to ten repositories.
- **The two halves are found in different ways, and deliberately so.** The
  socle's jobs are *computed*, from the `check-product.yml` this socle
  carries and from the call in the product's `ci.yml`, so a renamed leg is
  known before a single run exists; each job's input decides it, defaults
  included, since `sanitizer_command` is opt-out and `fuzz_command` opt-in.
  The product's own jobs are *observed*, from the check runs of its recent
  merged pull requests, intersected — nothing here can predict their names.
  The evidence is pull requests and never the tip of the default branch,
  which also carries what the tag pointing at it ran and the push-only runs
  besides: maelys-cli leaves a run named `ci` there that no pull request
  makes, and requiring it would have made every pull request wait forever.
- Observing the socle's legs too would have confused the two: right after an
  adoption the older pull requests still carry the previous names, and an
  intersection would have called a renamed leg intermittent and dropped it.
  An intermittent name is left out with the count that left it out.
- `github_list` reads an endpoint that answers an array. `github_api` keeps
  its shape — a mapping or nothing — because everything that reports on an
  absence relies on it.
- Swept over the fleet: the derivation now agrees with what every protected
  repository's pull requests actually produce, on all eight products that
  call the socle's check job.
- **Impact.** Nobody, and worth an hour: `protect DIR --apply` derives what your default branch should require instead of you typing it. Every repository that typed its contexts by hand should run it once.

## 0.42.0 — 2026-09-12

- **`preflight` reports a formula the tap serves for a repository that the
  repository no longer declares.** The tap is one repository for every
  product, so no product can see this from its own packaging; the socle
  pushes to it and reads the declaration, and is the only place the two sit
  together. A formula is tied to its product by the repository its `url`
  names, never by its own name — the case this exists for is maelys-datalog,
  whose formula the tap still serves at `v0.1.0-alpha.3` while the product
  stopped declaring a template at `alpha.4` and would carry a different name
  today, so matching on the name would have missed exactly that. A note, not
  a violation: the socle cannot know whether the formula is stale or whether
  the declaration is what went missing. In `preflight` and not `check`,
  because it reads one file per formula of the tap. Asked for by
  maelys-datalog, after maelys-platform found the tap serving a September
  archive six versions later.
- **`rehearse --channel` sets `CHANNEL_DRY_RUN=1`, which `channel.yml` never
  sets.** Exit 0 on an already-published version is the contract, and a
  script honours it by returning early — so the rehearsal proved the path
  that does *not* publish and, on its own, could never reach the one that
  does. The gap widens exactly as a channel starts working. A script that
  reads the variable takes its real publishing path under the registry's own
  dry run (`npm publish --dry-run`, `twine --dry-run`). maelys-datalog found
  the hole in the mechanism they had themselves proposed, with a publish
  command that resolved `dist/x.tgz` as a GitHub shorthand and had never run.
- **A channel that does not publish says so on the release page.** The
  release job is green and the channel workflow is red, and those are not the
  same page: a reader landing on the release saw assets, a manifest, and no
  hint that a registry was meant to hold this version and does not. The
  absent marker is the honest record for a machine; this is the honest record
  for a person, written where they are looking. Replayed on the same tag it
  does not say it twice.
- **Impact.** Products with a channel: re-adopt — a channel that fails now says so on the release page. Products with a formula: `preflight` reports one the tap still serves for you.

## 0.41.0 — 2026-09-12

- **A product declares the runner of the socle's macOS jobs.** `[runners]`
  holds one `macos LABEL...` line; a single label renders as a string and
  several as a label array, which is what `runs-on` takes. Until now the
  `render` and `publish` jobs of `tap.yml` were fixed on `macos-15` and the
  matrix of `check-product.yml` was written into the workflow with no input
  at all. The `build` job of `release.yml` was already a product's to
  declare, through a `[targets]` line naming labels, since 0.24.0.
- **`adopt` writes the line, and takes it away again.** The declaration
  reaches `release.yml`, which the socle owns, and `adopt` also maintains
  the one line it governs inside the `with:` of the job calling
  `check-product.yml` in `ci.yml` — the second thing the socle keeps current
  in a file that is otherwise the product's, after the `uses:` line.
  Removing the section removes the line, so the file follows the declaration
  in both directions; `check` reports the gap until the next adoption.
- **Honoured on a private repository only, and that is not a preference.** A
  self-hosted runner executes what the workflow checks out, on a machine
  somebody owns, and `check-product.yml`'s `check` job is reachable from a
  pull request. On a public repository a pull request carries anybody's
  code, so a public repository runs `macos-15` whatever is declared. The
  socle does not let a declaration put an outsider's code on a private
  machine.
- This resumes [#8](https://github.com/maelys-dev/maelys-release/pull/8),
  open since 6 September and 124 commits behind, whose gating condition had
  emptied under it: it moved the tag-triggered macOS legs to a self-hosted
  runner on a private repository, and named maelys-oci as the only private
  repository it would reach. maelys-oci is public now, and no private
  repository uses the socle's `release.yml` or `tap.yml` at all. What that
  pull request got right is kept whole — a self-hosted runner must never run
  a pull request's code — and what it hardcoded is declared instead, which
  is what was asked of the socle for branch protection, CI triggers and
  runners alike.
- **Impact.** Private repositories with a self-hosted macOS runner: declare `[runners] macos`. Everyone else: nothing — and no check name changed, which was the whole care of this version.

## 0.40.1 — 2026-09-12

- **A carrier that has stopped carrying the version is a note, not a
  refusal.** `bump_audit` wrote two messages and reached one verdict. The
  two readings do not weigh the same: a file that **still holds the old
  version** is an omission and nothing else explains it, so the release
  stops; a file that holds **neither** version may be a carrier this cut
  forgot, or one that has simply stopped naming a version, and the two read
  identically. Refusing there blocked a release with nothing downstream to
  lift it, because `[cut]` declares a command and not a list of files: the
  operator's only ways out were to make a file carry a version it should no
  longer carry, or to cut outside the tool.
- This is the twin of the limit 0.40.0 documented, and the dangerous half.
  A place the version *reaches* since the previous bump is invisible — a
  missed detection the product's own checks still catch. A place the version
  *leaves* was a false refusal. maelys-cli found it by measuring **all
  thirty bumps of their history**: twenty-nine were made by hand and every
  one of them is clean, including commits touching thirty, twenty-eight and
  twenty-five files, so the worry that a bump not made by `cut` would give a
  noisy baseline was the wrong worry. The one wide baseline came from a
  generated CLI reference that carried the version at `0.1.0 -> 0.2.0` and
  carries none today. They read the split out of the socle's own code before
  the socle did.
- `docs/conventions.md` states that one document per target is the rule
  rather than a limitation of `actions/attest`. SPDX repeats `DESCRIBES` and
  `documentDescribes` is an array, so a target that leaves a `tar.gz`, a
  `deb` and an `rpm` writes one document with three entries and the resolver
  already takes all three as subjects. Two tests cover it, one of which was
  a real gap: a wrong digest among several still stops the release. The
  matrix escape hatch for several documents is written in the conventions
  and deliberately not in the workflow, because no product needs it and a
  mechanism with no user is a mechanism nobody verifies. maelys-http made
  both points.
- **Impact.** Nobody: `cut` stops refusing on a carrier that has stopped carrying the version.

## 0.40.0 — 2026-09-12

- **`cut` audits its own write before it creates a branch.** It wrote
  `VERSION`, ran `[cut] after-version` when one was declared, and nothing
  read the result until the pull request's own checks did — after a branch
  was pushed and a pull request opened, and only where the product compares
  the two at all. `cut` now takes the last commit that moved `VERSION` and
  the files whose diff there dropped the old version and added the new one,
  and requires this cut to have moved the version in the same ones. The
  conjunction is what makes it usable: `CHANGELOG.md` adds the new version
  without dropping the old, so it falls out, and so does every file an
  adoption changed in the same commit — on a maelys-json release commit that
  touched eight files it leaves `VERSION` and one header.
- It is `cut` auditing itself, not the socle judging the product twice: the
  product contract stays with the checks `cut` waits for, on the exact
  commit. A product that has never released has nothing to compare with and
  the run says so; a carrier that has left the tree is a note. It lags by one
  release, and a place the version reached since the previous bump is
  invisible — the plan says what it found before anything is written, so the
  warning arrives before the branch.
- Reported by maelys-cli, from a `VERSION` and a header compared by `make
  check-version`. Two products were one cut away from it and not in the same
  way: **maelys-system** compares the two, so its next cut would have failed
  late; **maelys-egress** compares nothing, so its next cut would have gone
  green to the tag and published node and python SDKs whose `package.json`
  and `pyproject.toml` announced the previous version. Neither declares
  `[cut] after-version` today.
- The version is matched as a version and not as a substring of one. A digit
  or a dot on the left disqualifies, so `0.1.1` does not match inside
  `10.1.1`; on the right only a dot **followed by a digit** disqualifies, so
  it does not match inside `0.1.10` or `0.1.1.2` and does match in
  `0.1.1.tar.gz`. A first anchor that refused a dash and a trailing dot lost
  two real carriers of maelys-egress, whose README installs the archive by
  name.
- **Impact.** Nobody: `cut` audits its own write before it creates a branch.

## 0.39.0 — 2026-09-11

- **A product's SBOM is attested against the file it describes, and the socle
  never guesses which file that is.** `subject-path: dist/*` attests every
  file a build leaves, the SBOM included, so a verifier could confirm the
  document and the archive both came out of this workflow and nothing more.
  Nothing bound the one to the other. A product now declares `[sbom]` with a
  glob, and the release reads the subject **the document names itself** — an
  SPDX `DESCRIBES` relationship or the `documentDescribes` shorthand reaching
  an element with `packageFileName` or `fileName` and its `checksums`, or a
  CycloneDX `metadata.component` with its `hashes` — requires that file to
  exist in that target's `dist/`, and requires its SHA-256 to equal the one
  the document records. Then it attests that file with that document.
- Two ways of guessing were refused for the same reason. Pairing by file name
  imposes a convention and still guesses; attesting every package of a target
  gives one component list to a `tar.gz`, a `deb` and an `rpm` assembled by
  format, which is sometimes true and, when false, an attestation that is
  wrong rather than absent. 0.28.1 settled that rule for `migrate` and it
  holds here: naming a subject wrongly is worse than naming none. maelys-http
  proposed the reading that does not guess, against both of the socle's own
  options.
- The check runs even where nothing will be attested. A document that
  disagrees with the archive beside it is wrong on a private repository too,
  and there it is all that is left: the run then says the SBOM is published
  but not attested, and `preflight` says so before the tag exists, so a
  reader of the release knows which guarantee is missing.
- One document per target: `actions/attest` carries one predicate, so a glob
  matching two documents stops the release instead of attesting one and
  ignoring the other. A glob matching none stops it as well — a here-string
  built from no output still feeds one empty line, which would have left the
  attestation skipped without a word.
- **Both attestation bundles travel with the packages**, named after their
  target. A verifier offline needs the predicates, and one without the other
  says nothing: provenance alone does not bind the SBOM to the archive, and
  the SBOM predicate alone does not say where either came from. maelys-http
  keeps both and was right to say so.
- `docs/conventions.md` claimed a product needed no separate attestation for
  the files `package_command` leaves beside its packages. That confused the
  provenance of an SBOM *file* with a proof that it describes the archive
  beside it. Corrected, with what the socle actually does now.
- The 0.38.1 entry said the new workflow tests skip on the macOS runner.
  They do not: macOS carries `sha256sum` in `/sbin`, and that tag's own CI
  ran 167 tests with `skipped=10` on `macos-15` exactly as on Linux, against
  162 with `skipped=10` before. The tag is published with the sentence and
  cannot be moved; the entry now says what happened. The guard the SBOM step
  carries is real for another reason: the build runner is the product's to
  declare, and a self-hosted one carries whichever digest tool it was built
  with.
- **Impact.** Products publishing an SBOM: declare `[sbom]` and re-adopt; the document is attested against the file it names, never a guess. Everyone else: nothing.

## 0.38.1 — 2026-09-11

- **A release no longer publishes one target's bytes under a name two
  targets built.** `publish` collected the per-target artifacts with
  `download-artifact`'s `merge-multiple`, which extracts them in parallel
  into one directory: a name two targets both produce is not resolved, it is
  raced. The survivor may be either file, or a mix of both, and `SHA256SUMS`
  is then computed on it — a manifest that agrees with itself and describes
  bytes a target never built, with the other target silently absent from the
  release. The artifacts now stay in their own `incoming/dist-TARGET/`, and
  the step compares the digests of every name the manifest publishes before
  assembling anything. Two targets that disagree stop the release, and the
  message names both artifacts. Equal bytes are not a collision: a package
  independent of the architecture may be built by every target. Reported by
  maelys-http, which builds a source archive its three targets all name the
  same; every product of the fleet already names its packages after the
  target, so none of them changes behaviour.
- `tap.yml` keeps its `merge-multiple`, and the reason is not that a
  collision would be harmless: bottle file names are composed by Homebrew
  from the platform tag, not by the product's packaging script, so the
  product cannot omit what distinguishes them. That is the defect above —
  a name that forgets what varies — and it cannot arise there.
- `tests/test_release_workflow.py` runs the assemble step's own shell
  against artifacts on disk, the way `test_tap_workflow.py` runs the tap's
  publish step. It skips where `sha256sum` is missing, which is a
  development machine and not a runner of this fleet: macOS carries
  `sha256sum` in `/sbin`, and the tag's own CI ran these five tests on
  `macos-15` as on Linux. The tag published with this sentence claiming the
  opposite; it was wrong, and the count of skipped tests said so.
- **Impact.** Products building more than one target: nothing to do, but a release now refuses two targets that produce the same name with different bytes instead of publishing one of them.

## 0.38.0 — 2026-09-11

- **`rehearse DIR --channel NAME --tag vX.Y.Z` runs a product's publish
  script against a release that already exists.** `channel.yml` only ever
  runs on a signed tag, so the one contract it rests on — the publish command
  exits 0 without republishing when the registry already holds the version —
  had never been exercised anywhere, and a product could only discover its
  script was not idempotent by replaying a real release. It does what the job
  does: the release's own assets in `dist/`, the same substitutions and the
  same environment, `CHANNEL_RECORD` included.
- **And it compares the marker.** The object the `record` job would attach is
  composed here and set against the `channel-<name>.json` the release
  carries, ignoring `published` and `run`, which differ by construction. A
  disagreement anywhere else means the script records something the release
  does not carry, and the next publication would attach that instead.
- It refuses before touching anything: an undeclared channel, a tag that is
  not one, a release that does not exist, a non-empty `dist/` whose stale
  files would make the script publish what the release has not got. **The
  registry token is the operator's** — it passes through the environment, and
  the socle never reads one from a file, never supplies one and never prints
  one. What it downloaded is removed whether the run succeeded or failed.
- **`publish_command` is `bash` too.** 0.36.0 fixed `verify_command` and left
  this one on `sh`, which is dash on the runner and bash in POSIX mode on the
  operator's macOS: the same trap, in the one script that publishes
  irreversibly. A product regenerates the line at its next adoption.
- Proposed by maelys-datalog: *« C'est le test que je n'ai pas pu faire. »*
- **Impact.** Products with a channel: `rehearse --channel` lets you run your publish script against a published tag. Everyone else: nothing.

## 0.37.0 — 2026-09-11

- **A repository declares in `maelys-release.conf`, at its root.** It sat in
  `packaging/release`, and that was the wrong place: the eleven `packaging/`
  of the fleet hold **materials** — formula templates, systemd and launchd
  units, Containerfiles, a kernel config, a patch, a `.pc.in` — and never
  settings, while **eighteen repositories have no `packaging/` at all** and
  still want to declare a branch rule or a cut command. The name says the
  tool and the nature.
- **`adopt --apply` moves it with `git mv`**, in the same commit that moves
  the pin, so `git log --follow` still finds it. The old path is still read
  while a repository has not moved — losing its targets would be worse than
  the violation — and carrying both is refused, because the socle will not
  choose between two declarations. `check` exits 2 on the old path and
  `adopt` still runs: a status that blocked `adopt` would put the remedy out
  of reach.
- **The socle only ever reads this file, and that is now written down.** The
  comments a product puts beside each section are its reasoning, and they are
  the product's to keep. maelys-json's file explains in six lines why its
  version is materialised twice; nothing the socle does may cost that.
- **A section this socle does not know is named and skipped, never fatal.**
  Products pin the socle by commit, so a repository adding a section a newer
  socle understands would otherwise lose its targets, its channels and its
  gate in silence wherever an older socle reads the file — including in the
  fleet observer, which runs the socle each product pins.
- Two repositories carry the file already, both since this afternoon:
  maelys-datalog and maelys-json, the second having adopted `[cut]
  after-version` within an hour of 0.34.0 for the same reason as the first, a
  version materialised in a header its consumers assert on. The move costs
  them one `adopt --apply` each.
- Arbitrated against two other proposals, and both were mine or a peer's:
  `RELEASE` at the root would have been the thirteenth capitalised file of
  maelys-warden and would sit beside `RELEASING.md`, same radical, one prose
  owned by the product and one grammar read by the tool; a `release/`
  directory would need one file per section — seven of two lines for
  maelys-json, which needs one — and reads as a build output where two
  repositories already declare `build/release/bin`.
- **Impact.** Everyone: **required**. The declarations move from `packaging/release` to `maelys-release.conf` at the root; `adopt --apply` moves the file with `git mv` and keeps its history.

## 0.36.0 — 2026-09-11

- **The socle invoked its two product scripts with different shells.**
  `package_command` ran `bash scripts/package-release.sh`, and the generated
  `verify_command` ran `sh scripts/verify-release.sh`. `sh` is dash on Ubuntu
  and bash in POSIX mode on macOS, so a `set -o pipefail` in that script
  passes on the operator's machine and on the first stop of `cut`, and fails
  on the runner at the tag — the one moment nothing can be retried cheaply.
  Both are `bash` now. Reported by maelys-datalog, who nearly paid for it.
  A product regenerates the line at its next adoption.
- **The documented replay of a tag could not work, in either direction.** It
  said `gh workflow run release.yml -f tag=vX.Y.Z`, with no `--ref`. Without
  one the run starts from the default branch, and the `release` environment
  accepts tags `v*` alone — the socle requires that policy and `preflight`
  refuses a repository without it — so the run is refused at `publish` by the
  very guard the socle asks for. With `--ref vX.Y.Z` it runs, and it runs the
  workflow file at that tag, which pins the socle **that tag pinned**.
- So the page's claim that a replay applies a corrected socle was false both
  ways. A replay is for a run that failed for a reason outside the code — a
  cancelled job, an expired approval, a tap push lost to a race. **When the
  socle is at fault, the remedy is a new patch release of the product
  carrying the corrected pin**, never a replay of a tag that would repeat the
  fault. Corrected in the conventions, the managed instruction block and the
  seeded `RELEASING.md`. Reported by maelys-oci, who asked why the documented
  command had no `--ref`; the answer was worse than the question.
- **Impact.** Everyone with a `verify-release.sh` or a `package-release.sh`: nothing to do, but both now run under `bash` — a bashism that passed on your machine and failed on the runner at the tag no longer can.

## 0.35.1 — 2026-09-11

- **`rehearse DIR linux-x86_64` works again on an Apple Silicon host.** The
  rehearsal copied the working tree with a `tar` pipe, and GNU tar 1.35
  extracting under an emulated `linux/amd64` fails every `mkdir` with ENOSYS,
  "Function not implemented" — so the x86_64 rehearsal was unusable on the
  machines the fleet develops on, which are all of them. `cp -a` followed by
  removing `dist/` does the same work and survives the emulation. Reported by
  maelys-oci, reproduced here, and verified by a full `make check` of
  maelys-oci under `linux-x86_64` on this host.
- **`rehearse` refuses a git worktree rather than letting it fail inside the
  container.** A worktree's `.git` — and a submodule checkout's — is a file
  naming a directory elsewhere on the host, which the container has not got,
  so git inside the rehearsal reads a path that is not there. Also reported by
  maelys-oci, who worked around it with a full clone; the socle now says that
  itself, in seconds, instead of surfacing as whatever the product's build
  makes of a broken repository. The refusal comes before the search for
  `docker`, so it holds on a machine that has none — which is where the first
  shape of it was caught, by the macOS runner rather than by this laptop.
- **Impact.** Nobody: `rehearse DIR linux-x86_64` works again on an Apple Silicon host.

## 0.35.0 — 2026-09-11

- **`--field NAME` reads one member of a result without a `jq` expression**,
  in every command of the socle. It comes from agent-cli/v2.4.0 through the
  vendored framework rather than from code written here: the socle asked the
  contract for it instead of inventing a local spelling that four other
  Maelys tools would then have spelled four other ways.
  `declarations DIR --field targets` prints one target per line;
  `--field workflows --format jsonl` prints one workflow per line with its
  members named. Refused with `--format json`, because a filtered envelope
  would no longer validate against the command's `outputSchema`; a name the
  result does not carry fails rather than printing nothing.
- `dependencies/agent-cli-spec.pin` moves to **v2.4.0** and
  `dependencies/maelys-cli.pin` to **v0.5.23**, with `bin/maelys_cli.py`
  re-vendored. The conformance kit the socle runs is that tag's, so the new
  rules are checked here first.
- The managed instruction blocks name `--field`, so an agent reading them
  knows the result can be read a member at a time. A product picks the text
  up at its next adoption.
- **`cut` names again the command that applies its plan.** 0.34.0 shipped a
  plan that printed `cut: ready` instead of the line to run next, and nothing
  caught it: a test now does. Found while cutting 0.34.0 itself.
- **Impact.** Everyone: re-adopt for the managed blocks; `--field NAME` reads one member of a result without `jq`.

## 0.34.0 — 2026-09-11

- **`declarations` says what a repository runs, and when.** A new `workflows`
  field holds, per file of `.github/workflows/`, the events that start it, the
  branch and tag filters of its `push`, its jobs, its runners, and whether one
  of its jobs calls the socle. A repository's strategy — pull request, push,
  signed tag, hand — was spread over those files, and reading it meant opening
  every one of them in every repository. It is read from the files alone, so
  the shared CI, which has no API access, gets it too.
- **The text rendering turns the table.** The JSON is per file, because that
  is where the facts are read; a reader asks what happens *when*, so
  `declarations` prints one line per moment — pull request, push, tag,
  manual, called — and nobody needs `jq` to see a repository's strategy.
- **A workflow that runs twice on every pull request is now named.** `push`
  with no branch filter beside a `pull_request` runs the same jobs for the
  push and for the pull request. A **note**, never a violation: a repository
  may want it. Two products of the fleet do it without having chosen to.
- **The socle stops calling a refusal an absence.** `github_api` turned every
  failed call into `None`, and `preflight` read `None` as "the default branch
  is not protected". A private repository on a free plan answers **403** to
  that endpoint — which is GitHub declining to say, not a branch left open —
  and seventeen repositories of the fleet were reported unprotected while
  that was true of none of them, measured. The reader now separates an
  answer, an absence (404), a refusal (403 or anything else) and a missing
  `gh`, and `preflight` reports each as what it is.
- **A branch protected by a ruleset is protected.** The classic protection
  endpoint answers "Branch not protected" for a repository whose default
  branch a ruleset guards, and `agent-cli-spec` is exactly that: reported
  open, permanently, not only while the organization was locked. Both
  endpoints are read now, and the note says which of the two protects.
- **`cut` runs what a product declares before it writes anything, and
  commits what a version bump regenerates.** maelys-datalog found both by
  migrating onto `cut`, which is the only way either could have been found.
- **`[cut] after-version COMMAND` in `packaging/release`.** A product whose
  version is materialised somewhere besides `VERSION` — a generated header, a
  `package.json`, a formula — names the command that regenerates it. `cut`
  runs it between writing `VERSION` and the bump commit, and whatever the
  command touched joins that commit. Without it the bump commit is **red by
  construction** wherever a check compares the two files, and the first stop,
  which waits for the checks of that very commit, could never see them green:
  the operator had to push a second commit onto the release branch by hand,
  which is the ceremony `cut` exists to remove. It is not datalog's alone — it
  holds for every product that materialises its version twice.
- **The first stop runs `scripts/verify-release.sh` when the repository
  carries one**, with the host's target substituted, and refuses on its
  failure — before a branch, a commit or a pull request exists. It is the
  socle's own concept, already rendered into `verify_command` for the release
  runners: declared once and held at both ends, rather than a gate that ran
  in a product's old ceremony and nowhere in the new one.
- **What is not in the manifest is not published, and two texts said
  otherwise.** Since 0.31.0 `publish` copies from the build's artifacts only
  what matches the manifest globs or `*.sha256`; a file `dist/` holds outside
  them is attested and never reaches the release. `docs/conventions.md` and
  the `manifest_patterns` input description both still claimed the manifest
  decided nothing about publication. Both corrected. Found by maelys-datalog,
  whose build receipt was attested and absent.
- The write path of the first stop is now tested end to end, against a real
  bare repository with a signed commit: it was not when 0.33.0 shipped it.
- **A branch is named after the change it carries, never after the tool that
  created it.** The rule enters the managed blocks of `AGENTS.md` and
  `CLAUDE.md`, so every session of every repository reads it: a branch takes
  the prefix its change would take in a commit — `fix/`, `docs/`,
  `release/` — and `claude/` or `codex/` says who typed rather than what
  changes.
- **No list is closed, deliberately.** maelys-datalog, which reported this,
  already uses ten commit prefixes of its own and no two products share a
  set. Enumerating change types would import one repository's vocabulary
  into twelve; the rule is the correspondence between the name and the
  nature of the change. The one list the socle does close is the other side:
  the agents it writes instructions for, `claude` and `codex`.
- `check` **notes** such a branch and never refuses one. A branch name is
  not a property of the working tree `check` reads, and in CI the checkout
  is detached, where the ref is GitHub's and not the author's: the note
  fires where it is useful, on the author's own checkout before the push.
- The fleet-wide count belongs to maelys-platform, which reads the remote
  refs of every repository. The socle declares, the observer counts — the
  same split as the release gate of 0.30.0.
- Reported by maelys-datalog, who measured that the tool exposes no
  branch-naming setting and argued against a `WorktreeCreate` hook: a faulty
  hook does not misname a branch, it breaks session creation, and the trade
  is bad against a prefix.
- **Impact.** Everyone: re-adopt for the managed blocks. `declarations` says what a repository runs, and when.

## 0.33.0 — 2026-09-11

- **`maelys-release cut DIR X.Y.Z` carries out a release in two stops.** Two
  conventions held only as prose — a tag comes after the checks of that exact
  commit, and a release is never published from a branch — and no command
  applied either. The first stop refuses before it writes anything (a version
  that does not follow the current one, a worktree carrying more than
  `VERSION` and `CHANGELOG.md`, a missing or future-dated entry, a `HEAD`
  that is not the default branch up to date with `origin`, and the gate
  `preflight` holds), then writes `VERSION`, commits it signed on
  `release/vX.Y.Z`, opens the pull request and waits.
- **It waits for the checks to exist before it waits for them to finish.**
  Polling `commits/SHA/check-runs` until `total_count` is non-zero and
  nothing is pending closes the race a fleet product paid for: a checks
  command that answers at once when no run has registered yet reports green
  on a release nobody has built. The reading is paged: one commit of
  maelys-egress carries forty-eight check runs and the endpoint's default
  page holds thirty.
- **`cut DIR X.Y.Z --tag` signs the tag on the merge commit, never on the
  branch.** It reads the merged pull request, takes its merge commit,
  verifies that commit is on the default branch and carries `VERSION` =
  `X.Y.Z` with its dated entry, waits for every one of its checks, signs and
  pushes — then reads back what GitHub says of the signature. `origin/main`
  moves; the commit whose checks were read does not.
- **It never merges its own pull request.** The middle stop is GitHub's,
  under the repository's own rules. A command that merged for itself would
  work only where the default branch is unprotected, which is today the case
  everywhere in the fleet, and would teach twelve repositories that the
  releaser approves themselves.
- The gate is what the repository's CI cannot see: the operator's signing
  configuration, the tags already published, and — for a product the socle
  releases — the `release` environment `preflight` reads. The product
  contract is judged by the checks `cut` then waits for, on the exact commit,
  rather than a second time from a socle that may not be the one the product
  pins.
- `preflight` keeps its behaviour and its output; its body is now the two
  readers `cut` shares, `tag_checks` and `repository_checks`.
- This changes the managed instruction blocks and the seeded `RELEASING.md`
  template, so a product picks the text up at its next adoption. Nothing in a
  product's release mechanism changes, and the ceremony by hand remains what
  it was: `cut` is not required anywhere.
- Proposed by maelys-datalog, whose own `cut-release.sh` this deliberately
  does not copy on two points: it tags `origin/main` rather than the merge
  commit, and it merges its own pull request.

## 0.32.0 — 2026-09-10

- A channel that published says so, in one asset of the release named
  `channel-<name>.json`. It is written by a second job of `channel.yml`
  that runs no code of the product: no checkout, no `dist/`, only what the
  socle composes. `needs: publish` is what makes the marker an observation
  and never an intention — the job does not start unless the publication
  succeeded, so the asset exists if and only if the channel published.
- **One asset per channel, written once and never rewritten.** maelys-datalog
  asked for a receipt reattached to the release after each channel; a
  rewritten asset cannot be covered by `SHA256SUMS`, which is computed
  before it, and two channels publishing in parallel would lose one
  another's entry on the clobber. An additive asset answers both.
- A publish script with something to record about its publication writes a
  JSON object to `$CHANNEL_RECORD`; its fields join the marker. It is
  optional, and the socle records the fact of publishing without it.
- The generated caller grants `contents: write` to the channel job, which
  only the marker job uses: the job running the product's publish script
  keeps `contents: read`. This changes a managed file, so a product picks it
  up at its next adoption.
- Reported by maelys-datalog, whose own receipt had once claimed an npm
  package whose publication had failed with a 404, and whose channel entry
  now waits for a success before it is written.

## 0.31.0 — 2026-09-10

- **The job that runs a product's own `package_command` no longer holds a
  write token.** `contents: write` on GitHub is repository-wide: the build
  could rewrite the assets of releases already published, push to any branch
  — no repository of the fleet protects its default branch — and create
  tags. A compromised toolchain in that job held the repository, not a
  draft. It now holds `contents: read` with OIDC and attestations, and
  nothing else.
- The bytes cross the run as workflow artifacts, kept one day, instead of
  through a draft release. `publish` verifies what `build` produced, not
  what a writing job could have edited between the two: the former
  `sha256sum -c` compared artifacts against `.sha256` files that came from
  the same draft and the same job, which proved consistency and not
  integrity.
- The `prepare` job disappears. `publish` creates the release, fills it and
  publishes it, and is the only job of this workflow that may write. A
  release therefore asks for one approval instead of two, in front of the
  only job that can change anything.
- Reported by maelys-datalog, whose own release separates these privileges.
  Their question was precise — where does `publish` get the hashes it
  verifies — and the answer was the draft.
- **This reverses 0.15.1**, which moved the transport onto a draft release so
  that publication would not depend on the Actions artifact quota. That trade
  bought storage with a token, and the token was repository-wide. The
  artifacts come back with a one-day retention, and the reversal is named
  rather than slipped in: `maelys-oci` is private, so its releases now
  consume billed artifact storage for up to a day. The four other products on
  this mechanism are public, where that storage is free.

## 0.30.0 — 2026-09-10

- A repository declares the gate it wants, and `preflight` verifies that
  answer instead of assuming one. `[gate]` of `packaging/release` says
  `reviewer` or `none`; the socle fails only on a promise unkept, and a
  repository that has declared nothing gets a note. The socle reports the
  gap and leaves the choice where it belongs.
- `preflight` reads the release environment's protection rules at all, which
  it did not. It checked that deployments are limited to tags `v*` — what
  may publish — and answered `ok` on an environment that required nobody.
  The conventions call that environment the human gate; the socle had never
  seen it closed.
- **Measured across the fleet**: of twelve repositories, one requires a
  reviewer, six have a deployment policy and no reviewer, two have an
  environment with no rule at all, three have no environment. No repository
  protects its default branch. Nothing here turns any of them red, because
  none of them has declared anything yet.
- A gate its approver can walk around is named for what it is: when an
  administrator may bypass the reviewer, or the reviewer may approve their
  own deployment, `preflight` says the gate is a pause and not a control.
- An unprotected default branch is reported as a note. The socle's contract
  is about tags; it matters because `commit_verification:
  signed-on-default-branch` relies on that branch meaning something.
- Reported by maelys-datalog, whose environment had published twice
  unattended while their document made the approval an invariant.

## 0.29.1 — 2026-09-10

- A runner label must have the shape of one. `read_runners` accepted
  whatever it read out of a `runs-on:`, and that had two consequences worse
  than a stray label. A jq line of this repository's own `release.yml`
  passed as a runner; and because it did, `runs-on: ${{ fromJSON(matrix.runner) }}`
  counted as resolved, so the `unresolved` entry that should have shown the
  hole never appeared. Anything that is not a label now goes to
  `unresolved`, where an observer blocks on it.
- The block form of `runs-on:`, where the labels sit on the following lines,
  no longer reads as the single label `- self-hosted`. The value never
  crosses a line, and a `runs-on:` introducing a block or a `group:` mapping
  is reported unresolved rather than invented. A `{ group: … }` mapping too.
  No repository of the fleet writes those forms today; the reader was wrong
  about them anyway, and a control that refuses self-hosted runners must not
  be wrong in that direction.
- `unresolved` names the line, not just the file, so an operator finds what
  the socle could not read.

## 0.29.0 — 2026-09-10

- The managed `AGENTS.md` and `CLAUDE.md` blocks say where a product's prose
  lives: `maelys-dev/maelys-docs`, directory `<product>/`, with a
  neighbouring checkout, and documenting means opening a pull request there.
  maelys-platform's documentation policy has claimed for a while that the
  block says this. It did not: neither block mentioned maelys-docs, the
  prose, or documentation at all.
- The same bullet carries the distinction 0.28.1 rests on: **that repository
  is private, so it is never named from a public README.** The reader of a
  managed block has access to it; the reader of a README may not. The two
  rules belong together, and separating them is what let the socle plant a
  private reference in a public README.
- This changes a managed text, so it is a minor release and a product sees
  the bullet appear at its next adoption.

## 0.28.1 — 2026-09-10

- `migrate` no longer writes a private repository's name into a public
  product's README. It replaced the links it moved with a pointer built by
  copying the destination, and the destination is `maelys-dev/maelys-docs`,
  which is private: the socle planted the private reference that
  maelys-platform's audit blocks a repository on before opening it to the
  public. maelys-json carries one such pointer today, written when its prose
  moved.
- The socle now asks GitHub for the destination's visibility. A public
  destination is still named; a private one is not, and the report says what
  a human must still do. A visibility the socle cannot check is read as
  private: naming a destination wrongly is worse than naming none.

## 0.28.0 — 2026-09-10

- Managed agent texts (`share/agents/`) use CC-BY-4.0 with attribution to
  David Bromberg. The installer preserves their copyright, source and license
  notices, and a test asserts that it does, for both mechanisms. Other
  templates and the installed dependency-checkout script remain CC0-1.0;
  the source code stays MPL-2.0.
- **This changes a managed text**, so a product sees the notice appear inside
  its `AGENTS.md` and `CLAUDE.md` blocks at its next adoption. That is the
  whole point: attribution that does not travel with the text is not
  attribution.
- The copyright holder is corrected in the licensing declaration and in the
  `LICENSING.md` template the socle seeds. The template is written once, when
  the file is missing, and belongs to the product afterwards: a repository
  already carrying the former holder keeps it until someone changes it there.

## 0.27.0 — 2026-09-10

- `declarations` answers what maelys-platform still read with a pattern.
  `pinned` gains the file the socle is named in, `managedBy` carries the
  version stamped in the generated `release.yml`, and `runners` holds the
  labels a repository's workflows select. The fleet asked for the first and
  the third; the second is what retires the last pattern.
- **`declared` separates what a product asked for from what it gets.**
  `targets` and `manifestPatterns` return the effective values, defaults
  included, which made a fleet survey read "the fourteen products target
  exactly these three" where the truth was "no product declared one". That
  reading was a defect of this command, not of the survey.
- The runner reader does not repeat the mistake it replaces. Searching the
  text of `runs-on` for a label misses a matrix, and misses a repository
  that names no runner because every job calls a reusable workflow.
  maelys-oci is that second case today. So a matrix reference is resolved
  inside the file, including the `include:` form maelys-datalog writes,
  everything still unnamed is reported under `unresolved`, and `delegated`
  says the repository chooses none of its own. An empty label list is not a
  clean bill and the conventions say so.
- Measured on the fleet: no repository names a self-hosted runner and none
  is unresolved. The blind spot is latent, and it becomes live the day a
  self-hosted runner arrives through a matrix.

## 0.26.0 — 2026-09-10

- The `Fuzzing` section of `docs/conventions.md` is rewritten against a
  survey of the fleet, because the version before it asserted a fleet that
  did not exist. It claimed three products fuzz: nine do. It claimed nothing
  schedules `make fuzz` here: the socle runs it for maelys-http and
  maelys-oci, through `sanitizer_command`. It framed `make fuzz` as a
  campaign: in this fleet it is a bounded run, `-runs=10000` in
  maelys-egress, `-max_total_time=30` in maelys-oci. maelys-egress asked for
  this text to be settled and was told it already was; it was not.
- The harnesses live in `tests/fuzz/` in five repositories and `fuzz/` in
  four. The convention names the first as the one to prefer and the socle
  reads either, rather than a single layout the fleet does not follow.
- `check` observes fuzzing and never refuses it. A repository carrying
  harnesses reports whether the socle's job runs them, a job of its own
  does, or none does; the last is a note. Nothing here rises above a note,
  because `check` counts anything but `ok` and `note` as a violation, so no
  conforming repository turns red.
- `declarations` carries a `fuzz` object, `harnesses` and `runs`. It answers
  "who fuzzes" only for whoever reads it: `maelys-platform` reads workflows
  by pattern today and calls this command for nothing.
- The description of `fuzz_command` in `check-product.yml` loses the same
  three false claims.

## 0.25.1 — 2026-09-10

- The fuzz job of `check-product.yml` installs `libclang-rt-18-dev`, as the
  sanitizers job beside it already did. Without it a harness linked with
  `-fsanitize=fuzzer` does not link, so the job could only host a smoke
  target written as a standalone driver. maelys-egress reported this as the
  campaign being impossible; the campaign is refused here on its own terms
  and stays refused, but the corpus replay is not, and a product that spells
  its smoke target as a libFuzzer binary was silently locked out.
- The comment beside that step now names `docs/conventions.md` as the text
  to read. Two of the three points in that report were already answered
  there: the campaign has had no place in CI since 0.21.0, and the
  conventions state that there is no fleet build layout to assume for
  `docs/cli.reference`, naming maelys-cli's `build/release/bin`.

## 0.25.0 — 2026-09-10

- A product publishes to a registry through the socle. `channel.yml` is a new
  reusable workflow, and a `[channels]` line of `packaging/release` plus an
  executable `scripts/publish-channel.sh TAG CHANNEL` render one job per
  channel. This closes the last third of `maelys-dev/maelys-release#19`;
  maelys-datalog and maelys-mcp both kept their whole mechanism local partly
  for want of it.
- A channel is its own reusable workflow rather than a step of `publish`,
  because the permissions of a called workflow are static: they cannot depend
  on what a product declares, and one caller job that under-grants fails the
  whole run at startup, the release job included. A product that declares no
  channel never calls the workflow and never receives its scopes.
- The channel runs after the release is published, never before. A release
  can be redrafted, a registry publication cannot be withdrawn, so
  `publish-channel.sh` must exit 0 without republishing when the registry
  already holds the version.
- `github-packages` is the only registry served, and refusing the others is
  measured rather than chosen: trusted publishing matches an OIDC claim
  naming the socle rather than the product once a reusable workflow
  publishes, and PyPI documents that a reusable workflow cannot be a trusted
  publisher.
- A test now asserts that the generated caller grants every scope the
  workflows it calls declare. Four throwaway runs established that property
  once; the test holds it at every change.

## 0.24.0 — 2026-09-10

- The release mechanism stops deciding alone what a product builds. Its
  three targets and the three archive kinds `SHA256SUMS` covers were
  written into the workflow; they are now the defaults of two inputs,
  `targets` and `manifest_patterns`, and a product declares what it needs in
  `packaging/release`. maelys-datalog's D7 recorded a wasm target and an npm
  channel as candidates to bring upstream, and nothing here tracked them
  (`maelys-dev/maelys-release#19`).
- `[targets]` replaces the matrix rather than adding to it, so a product
  that adds one names the ones it keeps. A target line that names no runner
  keeps the runner the workflow holds for it, so changing a default runner
  still reaches a product that only added a target.
- `[manifest]` adds archive kinds. It decides what the manifest vouches
  for, not what is published: the build job already uploads all of `dist/`
  and the attestation already covers `dist/*`, so an artifact of an unnamed
  kind was published and attested but absent from `SHA256SUMS`.
- A declaration the socle cannot honour is a violation of the release
  scope, so `check` exits 2 and `adopt` refuses rather than letting a tag
  build from a file nobody read.
- A product that declares neither section sees no change: the resolved
  matrix and the manifest are byte for byte what 0.23.0 produced, and
  `adopt` writes the same files.
- This opens no publication channel. The socle's `publish` job holds
  `contents: write` and nothing else, and a called workflow cannot widen
  the token beyond what its caller granted, so a registry channel remains a
  separate decision.

## 0.23.0 — 2026-09-09

- `migrate` finishes what it reports. It rewrites every Markdown file of the
  product, not the README alone: a product had to repoint
  `examples/README.md` by hand, and reporting a problem while fixing half of
  it is worse than either extreme. A link whose target left keeps its text
  and loses its link; a path named in prose becomes the path it now has; a
  document that is itself moving keeps its own relative links.
- What the socle will not rewrite, it names with its file and line, in the
  plan and in the commit that asks for the pull request: a header, a
  Makefile or a script says what it says for reasons the socle does not
  know.
- A rule naming `docs/` as a whole is reported as well, because the
  migration changes what it matches. maelys-egress installs `docs/*.md` at
  `Makefile:486`, and that glob was about to match one file instead of
  nineteen without a word.
- Migrating a prose that maelys-docs already carries is refused with its
  reason instead of failing on an empty commit and an opaque git error.

## 0.22.1 — 2026-09-09

- A broken third-party apt source of the runner image no longer fails a
  product's CI. `apt-get update` is best-effort and reports a warning; the
  install that follows decides, and still fails loudly when a package is
  missing. GitHub's Ubuntu images carry a Google Chrome source that served
  a mismatched index today, and `update && install` turned every Linux job
  of the fleet red for a reason no product controls, the socle's own
  workflows included.

## 0.22.0 — 2026-09-09

- A pin may carry a `submodules` line, or `submodules recursive`, and
  `scripts/checkout-dependency.sh` then initialises the clone's submodules.
  Without it nothing is fetched: a submodule's commit is pinned by its
  superproject, but its URL comes from that repository's `.gitmodules`,
  which the pin does not name, so initialising one reaches a repository the
  product never declared. The update is shallow first and falls back when
  the server refuses to serve a commit it does not advertise.
- This is what the `repository` line of 0.21.0 was built for and did not
  finish: Mbed TLS carries a `framework` submodule, and `cmake` refuses to
  configure without it even with the programs and the tests off. maelys-http
  worked around it with a line in its own CI. Reproduced on their pin, and
  `cmake -S mbedtls -B b -DENABLE_PROGRAMS=OFF -DENABLE_TESTING=OFF` now
  configures from what the managed script alone leaves on disk.

## 0.21.1 — 2026-09-09

- The drift job failed for every product that takes the shared CI while
  keeping its own release, which 0.20.0 had just made possible.
  `check-product.yml` knows how to find the socle in the `ci.yml` line that
  calls it, but `pinned_socle()` read the pin from `release.yml` alone: such
  a product had no pin at all, the socle fetched by commit stayed labelled
  `untagged`, and the regenerated `ci.yml` drifted against its own committed
  line. It now reads the `ci.yml` line too.
- `.github/workflows/ci.yml` belongs to the conventions verdict, not to the
  release mechanism: the shared CI is offered to every mechanism, so its
  drift is reported where the product can act on it.
- The conventions say what was practice: a first adoption is its own pull
  request, because it changes what a repository builds, checks and
  publishes; an upgrade is not, and rides the commit that prepares the next
  release. maelys-http asked, adopting for the first time.
- A verdict that does not apply can no longer carry a violation. It did, and
  the command exited 2 while printing `conventions: ok` and `release
  mechanism: not applicable`: an exit code contradicting what a human reads
  is worse than either answer. The socle now refuses that state outright.

## 0.21.0 — 2026-09-09

- A dependency outside `maelys-dev` declares where it lives, on a
  `repository <https URL>` line of its own pin;
  `scripts/checkout-dependency.sh` clones that URL and refuses anything but
  an `https://` one. maelys-http pins Mbed TLS from a commit of
  Mbed-TLS/mbedtls, its distribution's version being under the security
  floor of its own policy header, and had no way to say so.
- `release.yml` gains `verify_command`, run on each target runner before
  packaging; the socle renders it from an executable
  `scripts/verify-release.sh TARGET`. The release builds what the tag
  names and never replayed the product's tests on that exact commit.
- `release.yml` gains `commit_verification`: `none` as before, `signed` for
  the commit's own GitHub-verified signature, `signed-on-default-branch`
  to also require it to be an ancestor of the default branch, so a tag
  cannot publish a commit that never landed.
- `check-product.yml` gains `fuzz_command`, a Linux-and-clang job beside
  the sanitizers, empty by default. The convention is `make fuzz` for the
  campaign, `make fuzz-smoke` for replaying the committed corpus in
  seconds, everything under `tests/fuzz/`, the corpus read-only for the
  smoke run.
- The provenance attestation's subject is `dist/*`: every file
  `package_command` leaves there is attested, an SBOM included. Said in the
  workflow and in the conventions, since a product asked.
- The pinned dependencies and `dependencies/packages` are conventions, not
  release declarations: `check-product.yml` reads them for any product that
  takes the shared CI, so a product keeping its own release now gets them
  verified too.

## 0.20.0 — 2026-09-09

- The shared CI is separable from the release mechanism, which 0.16.0 left
  half done: `check` stopped reporting a foreign `release.yml` as drift, but
  `check-product.yml` still derived the socle's commit from that file and
  refused outright a product that did not carry the socle's one. It now
  falls back to the `ci.yml` line that calls the workflow itself, so a
  product publishing by its own means runs the shared CI: one job in its
  `ci.yml` gives it the declarations, the pinned checkouts, the three
  targets and the conventions verdict, while its release workflow is never
  read, regenerated or reported.
- `adopt` installs `ci.yml` for a `custom` mechanism too, created once and
  owned by the product afterwards, with its socle line kept current. A
  repository whose mechanism is `none` keeps its workflows to itself.

## 0.19.0 — 2026-09-09

- `maelys-release migrate DIR --product NAME --documents FILE [--apply]
  [--push]` moves a product's prose into maelys-docs with its history and
  out of the product, as one transaction: a migration has two sides, and
  either alone is a defect. The list of documents comes from
  `maelys-platform docs --prose --only NAME --format jsonl` and is not
  recomputed, so the socle and the platform cannot disagree about what is
  prose.
- maelys-docs receives the rewritten history (`git filter-repo` then a merge
  with `--allow-unrelated-histories`), so `git log -- <product>/<file>.md`
  reads there, plus `dependencies/<product>.pin` and `<product>/VERSION` at
  the product's latest tag. The pin is the fleet's one format: the socle has
  refused `adapter/<NAME>_PIN` in a product since 0.14.0 and writes none
  here either, though the documentation policy of maelys-platform still
  names it. A product with no tag is refused. The product side
  travels as a branch for a pull request, never a write into the operator's
  checkout, and nothing leaves the machine without `--push`.
- The plan says what moves, what stays and why, and names every file of the
  product that still points at a moved document. On maelys-json it reported
  that `include/maelys/json.h`, `CONTRIBUTING.md`, `README.md` and
  `tests/vectors/README.md` name `docs/canonical-json-v1.md`.
- `check` now names that command as the remedy for prose it finds in
  `docs/`.

## 0.18.0 — 2026-09-07

- `maelys-release new DIR --product NAME --depends NAME@vX.Y.Z ... [--apply]`
  creates a Maelys repository in an empty directory: the MPL-2.0 `LICENSE`,
  `VERSION` at `0.1.0`, a dated `CHANGELOG.md` entry, a `README.md`
  skeleton, a `scripts/package-release.sh` stub that fails until the product
  implements it, one `dependencies/<name>.pin` per dependency with the
  commit its tag names, and then everything `adopt` writes for the declared
  mechanism. Plan by default.
- The command replaces the manual procedure of maelys-platform's
  `docs/operations/new-product.md`, which describes it as "à venir" and
  still names the pre-0.14 `adapter/<DEP>_PIN` layout; the pins it writes
  are `dependencies/<name>.pin`.

## 0.17.0 — 2026-09-07

- `docs/` of a product holds what a machine writes and what `LICENSING.md`
  engages; its prose belongs in `maelys-docs/<product>/`. `check` sorts every
  file of `docs/` into generated, engaged, data and prose, and names each
  prose file with its destination.
- The generated command-line reference is `docs/cli.md`, one name and one
  place for every product. `docs/cli-reference.md` and
  `docs/generated/cli-reference.md`, the three spellings in use today, are
  named with the `git mv` that fixes them.
- A file counts as generated when its first ten lines carry both the word
  `generated` and a refusal to be edited. Reading only the first line missed
  `docs/generated/config-reference.md` of maelys-egress, whose mark sits on
  line 3 under its title, and counted it as prose; requiring the refusal
  keeps prose that merely says "generated" in a sentence out. The rule is
  the contract rather than one spelling, since the generators live in
  maelys-cli and in the products.
- **The socle generates the reference itself.** `adopt` writes
  `docs/cli.md` and `docs/cli-contract.json`, `check` compares them, and
  `check-product.yml` does that in every product's CI. The Markdown still
  comes from maelys-cli's generator, which the socle does not reimplement:
  it finds it at the commit `dependencies/maelys-cli.pin` names, using a
  checkout beside the product when there is one and its own cache otherwise.
  A product therefore carries no rule, no path, no variable and no freshness
  check of its own: the `cli-reference` and `contract-check` targets of
  maelys-cli, maelys-egress and maelys-oci, three spellings of one rule, are
  deleted at their next adoption.
- What cannot be guessed is declared in `docs/cli.reference`: `[build]`, the
  directory holding the programs (default `build/bin`); `[programs]`,
  defaulting to the product's commands with its `lib*` formulas aside; and
  `[flags]` for the generator. maelys-oci's `--neutral-availability
  unpack-rootfs` moves there from its Makefile, maelys-cli its
  `build/release/bin` and the second program it documents; the three
  products that generate a reference build into three different trees, so
  the directory is declared rather than assumed.
- A repository that publishes libraries alone is told nothing about a CLI
  reference: maelys-system and maelys-json ship `libmaelys-sys` and
  `libmaelys-json`, no command, so the rule does not apply to them and no
  note asks for a file they cannot have.
- maelys-cli does not pin itself, so the socle uses the
  `tools/generate_cli_reference.py` it carries: the framework is held to the
  rule it serves, and loses its own target like the others. Checked against
  both maelys-oci and maelys-cli: the socle alone reproduces what each
  Makefile produced, byte for byte.
- The refusal is opt-in: `check --docs-contract`, and the `docs_contract`
  input of `check-product.yml`, turn those notes into violations. It stays
  opt-in for as long as `maelys-docs` does not exist, because a product
  cannot move prose to a repository nobody has created yet. Without it,
  every product keeps the verdict it has today.

## 0.16.0 — 2026-09-07

- The conventions of a Maelys repository are separable from the mechanism
  that publishes it. `adopt` installs the conventions of any product and the
  release files only of a product the socle releases; `check` returns two
  verdicts, and a product with a mechanism of its own passes without a word
  about workflows it owns. A repository declares its mechanism by the
  release.yml it carries: the socle's generated one, its own (`custom`), or
  none at all, which also means `custom`. Installing the socle's mechanism
  is explicit, `--mechanism maelys-release`: maelys-warden publishes through
  its own qualify and publish workflows and carries no release.yml, and the
  socle must not claim a repository that never asked. The socle never
  overwrites a workflow it did not generate either.
- The conventions are `VERSION`, `CHANGELOG.md` with its dated entry, the
  managed `AGENTS.md` and `CLAUDE.md` blocks, and the seeded `RELEASING.md`,
  `LICENSING.md` and `SECURITY.md`. A seeded file is written once when
  missing and owned by the product afterwards: `check` reports a missing one
  as a note, never as a violation. `CONTRIBUTING.md` is deliberately not a
  convention (docs/conventions.md, "Conventions and mechanism").
- The `AGENTS.md` and `CLAUDE.md` block of a product the socle does not
  release states the conventions instead of the socle's release rules.
- `preflight` and `rehearse` refuse a product whose mechanism is not the
  socle's: they replay a release this socle does not run.
- `check`, `adopt` and `declarations` carry `mechanism`, every check and
  planned file carries its `scope`, and `check` carries the `conventions`
  and `release` verdicts. A command reports only the checks that apply to
  the product it was given.
- This repository now carries the conventions it installs: `AGENTS.md`,
  `CLAUDE.md`, `RELEASING.md`, `LICENSING.md` and `SECURITY.md`, written for
  a socle that publishes a signed tag and no artifact.
- For a product the socle releases nothing changes: the generated files are
  byte for byte what 0.15.3 wrote, and its `check` verdict is unchanged. At
  its next adoption, a product missing a seeded file receives that skeleton.

## 0.15.3 — 2026-09-06

- `maelys-cli` is pinned at v0.5.19 and the vendored Python framework is
  refreshed from that commit: the trunk options `--progress`, `--verbose` and
  `--pager` exist on every command and in `globalOptions`, `pattern` is
  enforced by the parser as POSIX ERE, and `describe --summary` no longer
  carries `globalOptions`, `invariants` and `output`.
- `agent-cli-spec` is pinned at v2.3.1, the contract the framework is held
  to; the conformance test runs that kit.

## 0.15.2 — 2026-09-06

- Two products releasing at the same time raced on `maelys-dev/homebrew-tap`:
  the publish job of `tap.yml` cloned, committed and pushed once, so the
  second push was rejected and two releases out of three needed a replay
  with `gh workflow run release.yml -f tag=vX.Y.Z`. The push now fetches,
  rebases the formula commit onto the tap's `main` and pushes again, three
  attempts at most, each logged. A rebase that conflicts (the same formula
  published twice at once, which the signed-tag model excludes) is aborted
  and the job fails. Identity and signing are set in the clone's
  configuration instead of on the commit command, so a rebased commit is
  signed like the original. `maelys-release tap --apply` retries the same
  way and reports `pushAttempts`; the self-test runs the step's shell
  function and the whole step against a fake tap that another publication
  moves first.
- The publish job of `tap.yml` runs in the concurrency group
  `tap-<tap repository>` with `cancel-in-progress: false`: the formula jobs
  of one release, or a replay during a release, wait for each other. The
  block sits on the job of the reusable workflow, where it covers every
  caller of a pin without touching the generated `release.yml`, and leaves
  the render and bottle jobs parallel. GitHub scopes a concurrency group to
  one repository and keeps one pending job per group, so across products
  the rebased push is the guarantee, and a third publication of one
  repository queued at once cancels the pending one, to be replayed.
- Only the workflows change: the `release.yml` that `adopt` generates and
  the managed texts are the same, so a product picks this up by moving its
  pin at its next re-adoption, as a patch.

## 0.15.1 — 2026-09-05

- Release packages are uploaded directly to a protected draft GitHub release,
  verified there, and then published. Release publication no longer depends on
  the repository's GitHub Actions artifact-storage quota.
- A `workflow_dispatch` replay now runs the complete release and Homebrew flow
  for an existing signed tag through the current socle, while building the
  requested tag rather than the default branch.

## 0.15.0 — 2026-09-05

- Linux checks, sanitizers, tag verification and publication now run on the
  GitHub-hosted Ubuntu 26.04 x86_64 and arm64 runners. The rehearsal image is
  `ubuntu:26.04`. This raises the shared build baseline past Ubuntu 24.04's
  Mbed TLS 2.28.8, which lacks the security fix required by current Maelys
  products.
- `maelys-cli` is pinned at v0.5.15 and the vendored Python framework is
  refreshed from that immutable commit. `agent-cli-spec` remains current at
  v2.2.0.
- The workflow supply-chain pins are refreshed to `actions/checkout` v7.0.1,
  `upload-artifact` v7.0.1, `download-artifact` v8.0.1,
  `attest-build-provenance` v4.2.2 and actionlint v1.7.12.
- The relocation test uses a fully qualified destination ref, so it also runs
  from the detached checkout used for pull requests.

## 0.14.2 — 2026-09-05

- The socle's `VERSION` of 0.12.0, 0.13.1, 0.14.0 and 0.14.1 ended with a
  literal backslash-n instead of a newline, so every file generated from
  those tags carried `(0.14.1\n)` in its header (found by maelys-json,
  planning its adoption from a `git archive` of v0.14.1); 0.13.0 was
  correct. `VERSION` is fixed, `socle_version` refuses anything but
  `X.Y.Z`, and the self-test reads the file's bytes. A product that
  adopted one of those tags regenerates its header at its next
  re-adoption.
- The same escape had dropped the changelog entries of 0.13.1, 0.14.0 and
  0.14.1; they are restored below, and the self-test now holds the socle
  to its own rule: a dated entry for `VERSION`.
- The refusal to run from an archive of a tag gives the complete command:
  `--socle-sha` with the tag's commit obtained by `git ls-remote`, and
  `--socle-tag`.

## 0.14.1 — 2026-09-05

- `check`, `preflight` and `rehearse` on a product pinned before 0.5.0
  (maelys-json, on 0.2.8) relocated to a socle that had no
  `bin/maelys-release` and failed on a missing file. They now say that the
  pinned socle predates the command and cannot answer for itself, and name
  the way out: `adopt DIR --apply` from a current socle at a tag.

## 0.14.0 — 2026-09-05

Breaking, without a transition: the declarations of a product live in
`dependencies/`, named after what they hold.

- `dependencies/<name>.pin` replaces `adapter/<NAME>_PIN`: the file is named
  after the repository (`maelys-system.pin`), line 1 the nearest tag, line 2
  the pinned commit; no more upper-casing in two scripts.
  `dependencies/packages` replaces `adapter/PACKAGES`, same content. The
  socle's own pins move the same way (`dependencies/agent-cli-spec.pin`,
  `dependencies/maelys-cli.pin`).
- A product with an `adapter/` directory is refused by `adopt`, `check` and
  `preflight` with the migration in the message: `git mv` the files, delete
  `adapter/`, update the Makefile lines that read the pins. Every product
  re-adopts anyway for the unstamped texts; this is the same re-adoption.
- The managed `scripts/checkout-dependency.sh` reads `dependencies/NAME.pin`;
  `check-product.yml` is unchanged, it reads the declarations through the
  pinned socle.

## 0.13.1 — 2026-09-05

Found by maelys-egress's adoption of 0.13.0, the first by a product that
did not take part in the socle's design.

- The product name defaults to the `product:` of the `release.yml` the
  product already carries before falling back to the directory name: from
  a git worktree or a scratch clone, `adopt`, `check` and `preflight` used
  the directory name, regenerated `release.yml` for that wrong product and
  reported a drift, and Egress had to pass `--product` by hand. The drift
  hint names the command with its directory.

## 0.13.0 — 2026-09-05

- agent-cli-spec pinned at v2.2.0 and maelys-cli at v0.5.14, `bin/maelys_cli.py`
  refreshed by `vendor`: the trial options `--socle-sha` and `--socle-tag`
  are hidden as the contract now allows, listed by `describe` with
  `hidden: true`, accepted by the parser, absent from the synopses, the
  help and the completion. The kit's checks of hidden options pass.

## 0.12.0 — 2026-09-05

- `bin/maelys-release` is built on `maelys_cli`, the Python framework that
  maelys-cli 0.5.12 ships (`python/maelys_cli.py`), instead of its own
  implementation of the agent-cli/v2 contract: the parser, the envelopes,
  `help`, `describe`, the completion and the causal order of refusals come
  from the framework; the socle keeps its business logic and its text
  renderers. About 500 lines gone, one implementation of the contract in
  Python left, held by maelys-cli's rule that the Python follows the C.
- The framework is vendored: `bin/maelys_cli.py` is `python/maelys_cli.py`
  at the commit `dependencies/maelys-cli.pin` names (then
  `adapter/MAELYS_CLI_PIN`), byte for byte, its digest on the pin's third
  line. `self-test` verifies the digest offline and the file at the pinned
  commit online; `maelys-release vendor` refreshes the copy after a pin
  bump. The socle stays one fetch of one commit, in every product's CI and
  in the relocation cache; no checkout of maelys-cli is needed anywhere.
- Visible consequences: `version` reports `framework: maelys_cli python
  3.x`; the synopses listed every option, so `--socle-sha` and
  `--socle-tag` appeared in `adopt`, `check`, `preflight` and `rehearse`
  until 0.13.0 hid them.

## 0.11.0 — 2026-09-05

- `adopt` refuses a socle commit without a tag: a product pins releases of
  the socle, and a commit past the tag (maelys-cli's sibling checkout was
  `v0.10.0-2-g9dccfe0`) has no changelog entry, no trial and no
  compatibility promise. The refusal names the commit and the way out:
  check out a tag, or `--allow-untagged` for the trial of a candidate,
  which is how the socle itself is tried on a product before its tag.

## 0.10.0 — 2026-09-05

Feedback from maelys-cli after four socle versions in three days: the
socle's speed had become the maintenance of every product.

- The managed texts carry no socle version any more: `AGENTS.md` and
  `CLAUDE.md` blocks, the skill and `scripts/checkout-dependency.sh` were
  stamped with the tag, so every socle tag changed them in every product
  and `check` called it a drift. The version now lives in the `uses:`
  lines of `release.yml` and `ci.yml` alone; a socle tag that changes no
  text changes nothing in a product. One last re-adoption removes the
  stamps; after it, patch versions of the socle never touch a managed
  text (conventions: "Compatibility of the managed files").
- `rehearse DIR TARGET --check` replays `make check` (`--check-command`
  overrides) on the Linux target in the container instead of packaging,
  so a Linux-only failure (`EFTYPE` on maelys-cli) is found before the
  push, not by CI.
- Golden tests of the text rendering of `check` and `preflight` in their
  three states (conformant, drifting, not ready): the defects found since
  0.5.0 were all in the text rendering, which the self-test only sampled.

## 0.9.0 — 2026-09-05

- The provenance attestation follows the repository's visibility:
  `release.yml` and `tap.yml` take an `attestation` input, `auto` by
  default, which attests on a public repository and skips the step on a
  private one, where GitHub reserves attestations to paid plans (`Feature
  not available for the maelys-dev organization`, maelys-oci v0.3.0, three
  builds failed after packaging). `always` and `never` force it. A private
  release keeps the signed tag, the `.sha256` files and `SHA256SUMS`.
- `preflight` notes a private repository and what its release will lack,
  before the tag.

## 0.8.0 — 2026-09-04

Feedback from the maelys-cli release on 0.6.1, with the sibling socle
checkout already at 0.7.0.

- `check`, `preflight` and `rehearse` answer as the socle the product pins:
  started from another checkout, they fetch the pinned commit once into
  `~/.cache/maelys-release/<sha>` (`MAELYS_GIT_BASE` overrides the origin)
  and re-execute themselves from it, with a note on stderr in text mode. A
  sibling checkout that moved on no longer blocks a release;
  `MAELYS_RELEASE_NO_RELOCATE=1` keeps the running socle, `--socle-sha`
  names one. `adopt` does not relocate: moving the pin is its purpose.
- `preflight` in text mode prints the check part as `check` does, drift
  lines included, so the cause of "not ready to tag" is on the terminal
  and not only in `data.violations`.
- Not a change: an exit 2 envelope carries `ok: true`. The contract says so
  (agent-cli-spec §8: "a validation correctly executed that found
  violations (the envelope has `ok: true` and reports them in `data`)"),
  as maelys-cli's `MAELYS_CLI_EXIT_VIOLATIONS` and `maelys-hello check` do.

## 0.7.0 — 2026-09-04

- `describe --summary --prefix PREFIX`, the filtered discovery form that
  agent-cli-spec v2.1.0 adds: the descriptors of one command namespace,
  `filter: {"kind": "command-prefix", "value": PREFIX}`, `INVALID_COMMAND`
  when nothing matches, `VALIDATION_FAILED` on a misuse. `describe` declares
  the option with its grammar, `requires` and `conflictsWith`, and its
  `input.constraints`. The pin moves to v2.1.0 (kit: 111 checks).
- The attestation of a release is signed by the socle's reusable workflow,
  so verifying it needs `--signer-repo maelys-dev/maelys-release`; the skill
  and the `RELEASING.md` template said `--repo` alone, which fails with
  "verifying with issuer sigstore.dev" (found on agent-cli-spec v2.1.0).

## 0.6.1 — 2026-09-04

- `check` from a socle fetched by commit alone, as `check-product.yml` does
  (a depth-1 fetch, no tags), regenerated every managed file with the label
  `untagged` and reported a drift on all of them: the first CI run of
  agent-cli-spec on 0.6.0. When the running commit is the pinned one, the
  label the product pins stands; the commit remains the pin of record.

## 0.6.0 — 2026-09-04

Feedback from the second adoption round (maelys-cli, three socle versions,
six tags): the two structural returns and the two small ones.

- `check-product.yml` no longer takes the declarations as inputs: its job
  fetches the socle pinned by `release.yml` (a depth-1 fetch by commit, no
  full clone), runs `maelys-release declarations` on the product and
  installs what it says. A `ci.yml` cannot drift from `release.yml` any
  more, and one created by 0.5.0 keeps working: the old inputs are
  accepted and ignored.
- `adopt` manages the socle line of a `ci.yml` the product owns
  (`uses: .../check-product.yml@SHA # TAG`), as it manages the block of
  `AGENTS.md`; `check` reports a `ci.yml` that calls no `check-product.yml`
  as a warning, counted as a violation (exit 2) without blocking `adopt`.
  maelys-cli's CI stayed on `scripts/adopt.sh` after adopting 0.5.0 and
  broke at the first check; this names it before the merge.
- `declarations DIR`: the product contract as data (dependencies, packages,
  formulas, checks), exit 2 when invalid.
- `tests/test_contract_conformance.py`: the agent-cli/v2 conformance of
  `bin/maelys-release`, checked by the kit of maelys-dev/agent-cli-spec at
  `adapter/AGENT_CLI_SPEC_PIN` (v2.0.0), the repository where the contract
  born in Hermes and made a framework by maelys-cli is now written once,
  with its schemas. No pin on maelys-cli: the socle and the framework both
  pin the specification.
- `adopt`, `check`, `preflight` and `rehearse` refuse a socle checkout with
  uncommitted changes in `share/`, `bin/` or `VERSION`: what it writes
  names a commit that does not produce it, and the product's CI then
  reports a drift it cannot explain (agent-cli-spec's first CI run).
- The sanitizers job of `check-product.yml` runs with `CC=clang
  CXX=clang++` and says so; it ran gcc's sanitizers under a clang name.
- README: how the socle itself is released, on one product first.

## 0.5.0 — 2026-09-03

The rest of the maelys-oci feedback, and the socle's scripts become one
command of the agent-cli/v2 contract.

- `bin/maelys-release`, in Python (standard library, 3.9 or later),
  replaces `scripts/adopt.sh`, `rehearse.sh`, `render-formula.sh`,
  `update-tap.sh` and `self-test.sh` with the commands `adopt`, `check`,
  `preflight`, `rehearse`, `render`, `tap` and `self-test`, plus `help`,
  `version`, `describe`, `completion` and `__complete` as maelys-cli
  defines them. One catalog drives the parser, the help, `describe` and the
  completion; `--format json` renders an envelope on stdout, failures an
  envelope on stderr with a stable code and a hint; exit 0, 1 or 2 (a
  validation that found violations: `check` on drift, `preflight` when the
  tag would be refused). `adopt` and `tap` plan by default and write with
  `--apply`; `--dry-run` is refused as the contract requires. Breaking for
  products: their CI steps call `bin/maelys-release check . --product NAME`
  instead of `scripts/adopt.sh . --check`.
- `check` refuses to run from a socle other than the one `release.yml`
  pins: upgrading is `adopt --apply` from the new socle, never an
  accidental regeneration by whichever checkout is at hand.
- `rehearse DIR TARGET` replays the build job of `release.yml` for
  `linux-x86_64` or `linux-arm64` in an `ubuntu:24.04` container: socle
  and declared packages, pinned checkouts through the managed
  `scripts/checkout-dependency.sh`, `package-release.sh TARGET`, on a copy
  of the working tree; `dist/` receives the artifacts. Verified on
  maelys-oci 0.2.0 (linux-arm64, native).
- `check-product.yml`, a reusable CI workflow from the same declarations:
  checkouts, packages, `make check` on the three release targets, the
  sanitizers on Linux x86_64 (`sanitizer_command`), and the socle drift
  check against the version `release.yml` pins. `adopt` creates
  `.github/workflows/ci.yml` calling it when the product has none; the
  file then belongs to the product.
- Conventions: a formula depending on a sibling formula is published after
  it, in the order of the `adapter/*_PIN` graph; until then the product
  ships without a template.
- `tests/test_maelys_release.py` (18 tests) covers the contract surface,
  the refusals, the generated files, the checkout against a local bare
  repository, the preflight with an SSH-signed tag, `render` and `tap`
  against a local tap. The socle's CI runs it on Linux and macOS.

## 0.3.0 — 2026-09-03

Feedback from the adoption by maelys-oci: everything that failed there was
upstream of the tag (declarations, checkouts, preconditions), not in the
release itself.

- `adapter/PACKAGES` declares the apt (`[linux]`) and brew (`[macos]`)
  packages a build needs; `adopt.sh` emits them as `linux_packages` (after
  the socle's packaging tools) and `macos_packages`, and `--check` covers
  them. maelys-oci had to install jansson, libarchive, e2fsprogs and Mbed
  TLS from a fake checkout script.
- Dependency checkouts are generated: `adopt.sh` reads `adapter/*_PIN`,
  installs the managed `scripts/checkout-dependency.sh NAME` and writes one
  `dependency_checkout` line per pin. A product-written
  `scripts/checkout-*.sh` is refused (four identical ones in maelys-oci,
  diverging already on tag versus commit checkout); a pin whose line 2 is
  not a commit is refused. Breaking: delete the product's checkout scripts,
  point the product's CI at `scripts/checkout-dependency.sh NAME`.
- `adopt.sh` requires a dated `## X.Y.Z` entry in `CHANGELOG.md` for
  `VERSION`, so `make check` fails before the tag would.
- `adopt.sh DIR --preflight`: `--check`, then `tag.gpgsign` and
  `user.signingkey`, the previous `v*` tag annotated and signed, `vX.Y.Z`
  free, the `release` environment limiting deployments to tags `v*` (with
  `gh`); exit 3. Until now each of these was discovered by a failed
  workflow. Presence of the environment is not enough: GitHub creates it
  without rules on first use, and the five adopted repositories had it
  that way or not at all.
- Documentation: `render_command` receives `TAG OUTPUT NAME` in the README
  as in the conventions; the README no longer mentions an
  `extra_placeholders` input that `tap.yml` does not have; the adoption
  snippet points at `vX.Y.Z`; the conventions say `package-release.sh` may
  rebuild from clean. The skill and the managed block describe the
  declarations and forbid installing packages from scripts.
- `scripts/self-test.sh` covers the refusals, the generated lines, the
  checkout against a local bare repository and the preflight against a
  fixture repository with an SSH-signed tag.

## 0.2.9 — 2026-09-03

- The managed AGENTS.md/CLAUDE.md block and the Claude skill name the
  repository's actual formula templates (`packaging/homebrew/<name>.rb.in`
  for each template found, rendered through `@FORMULAS@`) instead of
  `packaging/homebrew/<product>.rb.in`, which does not exist when the
  formula is named after what it installs (`libmaelys-sys` in
  maelys-system).

## 0.2.8 — 2026-09-03

- The publish job of `tap.yml` styles the merged formula inside the staging
  tap instead of the loose copy: with the same class present in the staging
  tap, `brew style` on the loose file fails on `Lint/DuplicateMethods`
  (maelys-egress v0.13.1). Reproduced and verified locally.

## 0.2.7 — 2026-09-03

- The publish job of `tap.yml` no longer taps the shared tap before merging
  the bottle digests: with the product's previous formula in the shared tap,
  `brew style` saw its class twice and failed on `Lint/DuplicateMethods`
  (maelys-system v0.5.4). Only the bottle job needs the shared tap, to
  resolve dependencies.
- `scripts/update-tap.sh` accepts pre-release tags (`v0.1.0-alpha.3`).

## 0.2.6 — 2026-09-03

- `tap.yml` taps the shared tap before building bottles and merging their
  digests, so a formula that depends on another Maelys formula
  (`maelys-egress` on `libmaelys-sys`, `libmaelys-cli` on `libmaelys-json`)
  resolves it; both failed with "No available formula" on their first run.
- The generated caller workflow accepts `workflow_dispatch` with a `tag`
  input that replays the tap jobs of an existing signed tag and skips the
  release job, so a corrected socle publishes the formula of a release that
  already exists without a new tag.

## 0.2.5 — 2026-09-03

- The publish job writes `SHA256SUMS` from the archives that exist instead
  of expanding `*.deb` and `*.rpm` literally: a product that ships tarballs
  only (maelys-json v0.1.1, maelys-cli v0.5.3) failed there after its
  builds succeeded.

## 0.2.4 — 2026-09-03

- `tap.yml` trusts its local staging tap before loading the formula:
  recent Homebrew refuses formulas from untrusted taps ("Refusing to load
  formula maelys-dev/staging/libmaelys-sys from untrusted tap"), which
  failed the publish job of maelys-system v0.5.3 after the bottles were
  built and attached to the release.

## 0.2.3 — 2026-09-03

- The generated `tap-<formula>` jobs are granted `id-token` and
  `attestations` as well as `contents`: the `bottle` job of `tap.yml`
  attests the bottles, and GitHub refuses a reusable workflow whose nested
  job requests more than the calling job was granted (maelys-system v0.5.2
  failed at startup on that rule).

## 0.2.2 — 2026-09-03

- The generated caller workflow declares `contents`, `id-token` and
  `attestations` write permissions at the top level: GitHub refuses a job
  calling a reusable workflow with more permissions than its workflow
  declares (`is requesting 'attestations: write, id-token: write', but is
  only allowed ... none`), which made the first real release start-fail.

## 0.2.1 — 2026-09-03

- `adopt.sh` writes one tap job per `packaging/homebrew/*.rb.in`, named
  after the formula, so a repository can publish a command and a library or
  a formula named differently from the repository (`libmaelys-sys`). The
  product renderer receives the formula name as a third argument.

## 0.2.0 — 2026-09-03

- `scripts/adopt.sh DIR [--apply|--check]`: writes the product's
  `release.yml` from the socle version it runs from, installs the
  maelys-release managed block in `AGENTS.md` and `CLAUDE.md`, the Claude
  skill and a `RELEASING.md` template; `--check` exits 2 on drift.
  `scripts/self-test.sh` exercises it and runs in the socle's CI with
  actionlint and shellcheck.
- `tap.yml` builds bottles on the macOS runners named by the `bottles`
  input, attests them, attaches them to the GitHub release and merges their
  digests into the formula before publishing it. The formula keeps its
  source URL.
- `docs/conventions.md`: versions and signed tags, dependency pins, packaging
  contract, formula naming (a command after its binary, a library with a
  `lib` prefix), open products with source plus bottles versus closed
  products with bottles only, runner and secret policies.
- `share/` texts are CC0-1.0 like maelys-cli's.

## 0.1.1 — 2026-09-02

- The tap workflow fails explicitly on an unrendered placeholder.

## 0.1.0 — 2026-09-02

- Reusable `release.yml` and `tap.yml` workflows and the matching scripts.
