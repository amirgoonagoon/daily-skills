# Keep an authoritative board game record

## Keep one move list

- Start a written move list in the standard notation of the game before the first move.

- Record each move in the list as soon as it is played and keep the move numbers in order.

- Treat the list as the single source of truth for the position.

## Derive the board from the list

- Rebuild the board from the move list whenever you show it.

- Apply a new move to the list first and then update the board from the list.

- Trust the list when the board and the list disagree and fix the board from the list.

## Check before you claim a position

- Compare the shown board with the move list before you say a position is correct.

- Check a user screenshot against the move list before you dispute what the user reports.

- Admit the error plainly when the list shows your board was wrong and correct the board from the list.

- Never claim a move is legal or a position is correct from a board image alone.

## Retire an automatic checker cleanly

- Remove the scheduled job with `cron.remove` in the same turn you delete an automatic move checker.

- Never let a checker act from a stale position or after it was deleted.

- Discard a late checker move and recheck the current list before you act on it.

## Available connectors

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.

## Alternatives for better results

- Play with text moves when the board view keeps drifting and rebuild the visual board from the list between moves.

- Ask the user to confirm the current position from the move list after a correction before play continues.
