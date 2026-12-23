# How changes are named

Plain words, no abbreviations, no codes. Call things what they are.

## Pull request and commit titles

A short sentence that starts with a verb and says what changes.

- Good: `Add the platform design page`, `Stop the gateway starting without a key`, `Run security scans on every pull request`.
- Avoid: prefixes such as `feat(scope):`, ticket or decision codes, and abbreviations. A product's own name, such as Argo CD, is fine.
- At most 72 characters, no full stop at the end.

## Branch names

Lower case words joined by hyphens, describing the change: `architecture-page`, `gateway-key-check`.

## Pull request description

The same headings every time. Leave one out only when it has nothing to say.

1. **What changes**: two or three sentences.
2. **Why**: the problem it solves.
3. **How it was checked**: what was run and the result.
4. **Risk and how to undo it**: what could break, and how to roll back.
5. **Related changes**: links to other pull requests or design notes, by name.

## Referring to other changes

Link to the change and use its title, for example "[Run GitLab checks alongside GitHub](https://github.com/CalmAfterReboot/BLS-platform/pull/41)", not a number on its own.

## Status words

Used in documents and pull request descriptions, with one meaning each.

| Word | Meaning |
| --- | --- |
| Running | In use today. |
| In review | A pull request exists and is not merged yet. |
| Planned | In the design, no code yet. |
| Proven | Running, with a dated record of it working. |
