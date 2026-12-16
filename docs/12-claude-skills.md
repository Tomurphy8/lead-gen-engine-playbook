# 12 Claude skills

You get six skill templates in `skills/` that make an agent run each process in this repo the same way every
time. A skill is a folder with a `SKILL.md` file, and Claude Code follows its procedure when a request matches its
description.

## The six skills

| Skill | Use it for | Ties to |
|---|---|---|
| `lead-gen-stack` | Any list build, top-up, data tool choice or market-size claim | Docs 03 to 10, `coverage_check.py` |
| `email-waterfall` | Finding and verifying email addresses for named buyers; a finder that finds nothing | Doc 05, `waterfall.py`, `finders.py`, `verify.py` |
| `targeting-review` | The weekly check of which segments get sends | Doc 11 weekly routine |
| `cold-email-checklist` | Every piece of cold copy before it loads | `skills/cold-email-checklist/scripts/score_email.py` |
| `ats-hiring-signals` | Hiring signals from public job boards | Doc 07, `sources/ats_boards.py` |
| `data-vendor-pilot` | A new vendor key, a proposed purchase | Docs 09 and 10 |

## Structure of a skill

```
skills/<name>/
  SKILL.md            # frontmatter + the procedure
  scripts/            # optional: scripts the procedure runs
```

`SKILL.md` starts with YAML frontmatter, then five sections:

```markdown
---
name: email-waterfall
description: What the skill does, then the phrases that should trigger it. Use for "find emails for this list", ...
---

# Email Waterfall

## When to Use
## Quick Reference
## Procedure
## Pitfalls
## Verification
```

- `name`: lowercase, hyphens, the same as the folder name.
- `description`: Claude reads this to decide whether to load the skill. Say what the skill does and list the words
  people use when they need it.
- **When to Use**: the situations, in a short list.
- **Quick Reference**: the tables and commands someone needs mid-task: order, prices with read dates, endpoints,
  thresholds.
- **Procedure**: numbered steps with exact commands and the output to expect.
- **Pitfalls**: mistakes that happened, each with the fix. Add one every time a run goes wrong.
- **Verification**: checks that prove the job is done, each one a command or a count.

## Install

Personal skills (every project on your machine):

```bash
mkdir -p ~/.claude/skills
cp -r skills/* ~/.claude/skills/
ls ~/.claude/skills
```

Project skills (shared with the team through the engine repo):

```bash
mkdir -p .claude/skills
cp -r skills/* .claude/skills/
git add .claude/skills && git commit -m "Add lead engine skills"
```

1. Start a new Claude Code session after you copy the skills.
2. Ask "which skills do you have for lead generation?", or type `/` and look for the skill names.
3. Run a skill by name, for example "use the email-waterfall skill on out/people.csv".

## Make them yours

The templates are generic. Replace the placeholders, add your own house rules and keep the structure.

1. Replace the price tables with your own plans and the date you read each vendor page.
2. Add your segments and personas to `lead-gen-stack` and `targeting-review`.
3. Add your banned words and opt-out line to `cold-email-checklist` and to `BANNED` in `score_email.py`.
4. Point the file paths at your engine folder.
5. Add your own pitfalls after each run.

Keep secrets out of every skill. A skill names the env var (`MILLIONVERIFIER_API_KEY`), never the value.

## Writing new skills

Write a skill when you have done a multi-step process twice and expect to do it again. Good candidates from this
engine: reply triage, campaign launch checklist, inbox health check, list rescue (old leads re-verified), sequencer
lead archive.

Follow these rules for each new skill.

- Write steps as behaviour ("rank segments by interested replies per 1,000 sends"). A model tends to repeat a
  list of prohibitions back in its output.
- Give exact commands and the output to expect. A smaller model can then run the skill with no other context.
- Put measured numbers in with their source and date ("one operator, Oct 2026, n=4,803").
- Keep each skill under about 300 lines. Move long reference tables to a second file in the folder and link them.
- Any step that spends money or sends email stops for a person's yes.

## Skills and agents together

The orchestrator session (doc 11) loads a skill and gives one task to a subagent. Name the skill in the brief.

```
Use the data-vendor-pilot skill. The new key is AIARK_API_KEY. Test set: fit companies from the last 30 days with
0 leads. Stay inside the free credit. Return the result table only.
```

The reviewer subagent loads the same skill and checks the result against its Verification section.
