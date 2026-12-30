# mm-unsloop

A plugin with writing rules for text that other people will read, including drafts. It avoids the patterns that give away machine-written text and matches tone and format to purpose and audience. [Deutsche Fassung](README.md)

| Skill | Language | Check script |
|---|---|---|
| `at-unsloop` | Austrian German | `pruefen.py` |
| `en-unsloop` | American English | `check.py` |

The skills apply on their own as soon as you write or revise a text in their language. The plugin runs in the Claude app, Cowork, Claude Code, ChatGPT and Codex.

## Installation

### Claude

Through your Claude account, the plugin is available in chat, in Cowork and in Claude Code:

1. In the Claude app, open "Customize" and then "Plugins".
2. Click "Add" and "Add marketplace", then enter `marcomarkl/mm-unsloop`.
3. Select the plugin mm-unsloop and install it with "Add".

Turn on "Sync automatically" for the marketplace to get new versions without further steps. In the terminal, the plugin appears in Claude Code 2.1.273 or later if you are signed in with the same account.

Without a Claude account, one line in Claude Code 2.1.275 or later is enough. This installation stays on the computer. Skip it if you already have the plugin through your account.

```
/plugin install mm-unsloop --marketplace marcomarkl/mm-unsloop
```

### Organizations

An owner on Claude Team or Enterprise can upload `mm-unsloop-plugin.zip` from the [latest release](https://github.com/marcomarkl/mm-unsloop/releases/latest) for everyone. The full guide, which also covers a private company marketplace, is in German: [docs/unternehmen.md](docs/unternehmen.md).

### ChatGPT and Codex

In ChatGPT on the web, open "Plugins", choose "Add ZIP file" and upload `mm-unsloop-plugin.zip` from the latest release. It contains both skills. In a managed workspace, an admin has to allow uploads. If that does not work for you, upload `at-unsloop.zip` and `en-unsloop.zip` as single skills.

Admins can connect the repository in the Admin Console under "Plugins", "Add" and "Import marketplace". ChatGPT then syncs it daily.

In the Codex CLI, add the marketplace like this:

```bash
codex plugin marketplace add marcomarkl/mm-unsloop
```

After a restart, the ChatGPT desktop app lists it as a source in its plugin directory, and you install the plugin from there.

Since version 0.176, the Codex CLI shows the model only the names of skills, not their descriptions. To let the skills apply on their own, add this to `~/.codex/config.toml`:

```toml
[features]
omit_skill_descriptions = false
```

Download only the three ZIP files attached to the release. GitHub creates "Source code (zip)" from the whole repository, and it cannot be uploaded as a plugin.

### Moving from at-unsloop and en-unsloop

mm-unsloop replaces the two earlier plugins. Install it, then remove the old ones and their marketplaces, otherwise each skill is loaded twice. The skill names are unchanged. Only calls that include the plugin name are different: `mm-unsloop:at-unsloop` and `mm-unsloop:en-unsloop`.

## Check scripts

Both scripts report patterns such as em dashes, piled-up contrast figures, colon reveals, keyword lists without a verb, words from the wrong variety of the language and leftovers from other tools. Findings are hints, not verdicts. The scripts need only Python 3.9 or later.

```bash
S=plugins/mm-unsloop/skills
python3 $S/en-unsloop/scripts/check.py text.md
python3 $S/en-unsloop/scripts/check.py - < text.txt
python3 $S/en-unsloop/scripts/check.py --json text.md
python3 $S/en-unsloop/scripts/check.py --rules
```

Use `--ignore-rule NAME` to switch off a rule; it can be repeated. To exempt a passage, put `<!-- check:off -->` and `<!-- check:on -->` on lines of their own around it. The exit code is 0 without findings, 1 with findings and 2 on errors, for example when a word list is missing or an exempt passage is not closed.

New words go into the tables in `references/american.md` and `references/ai-vocabulary.md`. In the first one, only rows with "yes" in the "Check" column are reported. Write out every inflected form, because the script adds no endings.

## License

MIT, see [LICENSE](LICENSE).
