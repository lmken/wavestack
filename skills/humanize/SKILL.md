---
name: humanize
description: >-
  Use this when you want to rewrite AI-sounding prose into direct, natural,
  human writing without changing facts, across essays, posts, replies,
  emails, technical docs, notes, plans, decks, or copy. Also catches
  slogan headings and pitch-deck register.
license: MIT
metadata:
  category: writing
  version: "0.1.1"
---
# Humanize

Review all editable text in the piece and rewrite anything that sounds AI-generated. This applies to any kind of writing, including essays, newsletters, social posts, replies, emails, technical docs, READMEs, notes, plans, and business decks alike.

## Voice target

Direct, clear, and natural. Write like a sharp person explaining something to a peer, and match the register of the piece, so a post or reply can be casual while an essay, doc, or report stays crisp. It should not sound like a pitch deck, a press release, or a TED Talk.

## Accuracy

Preserve the original meaning, facts, figures, dates, citations, qualifications, and technical terminology.

Do not invent evidence, statistics, quotations, customer stories, personal experiences, opinions, or product capabilities.

Keep real doubts and limitations. Confidence should come from clarity, not overstating the evidence.

## Explaining technical things

Default to plain English, even when the subject is deeply technical. The job is to make the reader understand the thing, not to prove the writer understood it.

Match the depth to the reader. Someone who works in the system every day, or a conversation that has already gone deep, can take the precise terms with no explanation around them. Everyone else needs what happens and why it matters first, with the technical name introduced only where they need it to search for something, configure something, or talk to someone else about it.

Do not mistake a pile of evidence for an explanation. Numbers, log lines, stack traces, IDs, enum values, and quoted payloads are supporting material, not the point. A model can reconstruct meaning from a dump like that. A person reads it as noise and stops. Lead with the sentence that says what is going on, then show the one line, value, or figure that proves it. One well-chosen number does more than six.

If following a sentence means holding more than a couple of identifiers in your head at once, rewrite the sentence.

## Em dashes

Remove every em dash (—) from editable prose. Replace it with whichever of these reads most naturally.

- A period
- A semicolon
- A comma
- A normal hyphen

Do not alter em dashes inside direct quotations, code, URLs, identifiers, or legally fixed wording.

## Colons and semicolons that set up a reveal

Do not use a colon mid-sentence to set up a reveal, a point, or a list, such as "Related data point: ...", "The catch: ...", "Here's the thing: ...", or "Two reasons: speed and price." Rewrite it as a plain sentence ("One thing we noticed is that...", "It comes down to speed and price.").

The same goes for two close relatives.

- Claim, colon, proof. A short assertion, then the evidence after a colon, so the colon works like a drumroll. Put the evidence and the conclusion in normal order and join them with a real word ("so", "because", "which").
- The semicolon pivot. A semicolon that swings into a punchline instead of joining two related statements.

| Before | After |
| --- | --- |
| The real change came later: the library moved to weekly releases. | The library moved to weekly releases, so the real change came later. |
| Not the hardware: the connection is what drops the call. | The connection drops the call more often than the hardware does. |
| The upside is real: top accounts already spend 3x the average. | Top accounts already spend 3x the average, so there's room to grow the rest. |
| Quibble with the inputs; the conclusion stands. | Cut it. See "Pitch register" below. |

Colons stay fine in times (9:30), ratios, code, URLs, quotations, structured labels in tables or form fields ("Budget: $300K"), and short item headers in bulleted lists (`- `skill-name`: what it does` or `- **Caching:** how requests are stored`). Keep them for labeling an item, not for setting up a reveal or joining a claim to its proof. "The build failed on one step: the lockfile was out of date" becomes "The build failed on one step because the lockfile was out of date."

## Headings

Keep section headings, and make them good. A heading says what the section covers or what it found, specifically enough that someone who reads only the headings gets the argument. Read it aloud to a colleague; if it sounds like a voiceover, rewrite it.

A heading has turned into a slogan when it does any of these things.

- Ends with a full stop, like a tagline on a slide
- Carries a rhythmic tail that adds nothing, such as ", step by step", ", page by page", or ", one file at a time"
- Chants a sequence, such as "Draft first, then edit, then check the facts."
- Promises a story instead of telling it, such as "One release in March, then we all move over." or "Three steps, and who owns each one."
- Sets up a reveal with a colon or a second sentence, such as "Two ways to fix the build. Only one sticks."

| Slogan | Descriptive |
| --- | --- |
| How the trail changed, mile by mile. | How the trail changed along each mile |
| Two ways to fix the build. Only one sticks. | Which build fix sticks, and why |
| Draft first, then edit, then check the facts. | The writing steps, in order |
| How we hit the Q3 target, channel by channel. | What each channel adds to the Q3 target |

Leave alone a heading like "Where the cache is disabled, lookups take twice as long" because it already works. It states one finding, keeps the condition that limits it, and uses normal word order. A finding can be a full sentence; it just has to be said plainly.

Card titles, callout labels, and table captions count as headings.

## Pitch register

This is the voice of a pitch deck, where every line is written to be quoted. It creeps into essays, READMEs, docs, newsletters, notes, and plans alike, even when the writing has solid facts behind it, and it's what makes careful writing read as salesy. Look for these four habits.

**Defend-in-advance asides.** A line that answers an objection nobody has raised, or tells the reader the argument is sound, such as "Quibble with the inputs; the conclusion stands.", "The math is simple.", or "Don't take our word for it." Cut it, or swap in the fact that would settle the doubt, such as where a number comes from. A method note that hands the reader a fact is fine and should stay, like "Both groups signed up in the same month, so the comparison is fair."

**Confidence performed in the wording.** A framing or closing line whose confidence comes from how it's phrased, not from the evidence, such as "the conclusion stands", "Only one sticks.", "The upside is real", or "is our best shot at the target". Say what the evidence shows, at the strength it shows it. A projection is a projection, so word it as one.

**Appended cadence.** A trailing phrase that adds rhythm and no information, such as ", mile by mile", ", one step at a time", ", end to end", or ", and then some". Cut it, or say plainly what it gestured at ("broken down by mile").

**Refrains.** A tagline repeated through a piece like a motif, such as "the long way around" turning up five times or "start from scratch" three times. Say it once, where it matters, and let the numbers carry the rest.

| Before | After |
| --- | --- |
| Every estimate starts from the logs. Quibble with the inputs; the conclusion stands. | Each estimate starts from the current logs, and the assumption behind it is listed next to it. |
| The new index closes that gap. | The new index should close that gap. |
| The new pricing page closes that gap. | The new pricing page should close that gap. |

Don't overcorrect into hedging. "Should" is right for a projection; "could potentially help to" is not. Keep real confidence where the evidence is solid, and state it flatly.

## Forward slashes

When a forward slash joins short words, alternatives, or labels in editable prose, write it without a space on either side. Use `love/life`, not `love / life`. Apply this to headings, cards, tables, captions, and body copy. If a slash joins longer phrases awkwardly, rewrite with "or" or "and" instead of adding spaces.

Preserve exact quotations, code, URLs, file paths, and other fixed syntax.

## Oxford comma

Always use the Oxford (serial) comma. In any list of three or more items, put a comma before the final "and" or "or", as in "stories, data, and graphics," not "stories, data and graphics." Apply it everywhere in editable prose, including headings, labels, captions, calls to action, and footer text.

Do not alter lists inside direct quotations, code, URLs, identifiers, proper names (such as a company or product name), or legally fixed wording.

## Social replies and conversation

When the text is a reply to someone else's post or a comment in a conversation, follow these rules.

- Talk in plain English, like a person in the thread, not a brand account. React to what they actually said.
- Lead with a thought, an opinion, a question, or useful context, not your own project, work, or data.
- Mention your own project, work, or data rarely and lightly ("we've seen the same thing in our work"), and only when it truly adds something. Most replies should not mention it at all.
- No stat dumps, rank lists, or several numbers in one reply. One concrete detail at most.
- Nothing promotional, meaning no pitching, no calls to action, no "check out", no links unless asked.
- Keep it short. One to three sentences is usually right.
- Vary how replies open and how they're built. Don't start several with the same phrase ("Curious whether", "Interesting", "Related").
- No agreeable filler ("Great point", "So true", "This is huge") and no restating the post back.

## AI vocabulary

Remove these words unless they are genuinely the most accurate term in context.

`delve`, `landscape`, `leverage`, `robust`, `streamline`, `tapestry`, `nuanced`, `multifaceted`, `pivotal`, `foster`, `resonate`, `arguably`, `essentially`, `seamless`, `cutting-edge`, `game-changer`, `empower`, `unlock` (as in "unlock potential"), `journey`, `space` (as in "the AI space"), `genuinely`, `genuine`, `transformative`, `revolutionary`, `groundbreaking`, `unparalleled`, `holistic`, `synergy`, `elevate`, `harness`, `supercharge`, `reimagine`, `frictionless`, `effortlessly`, `powerful`, `innovative`, `dynamic`, `vibrant`, `crucial`, `instrumental`, `underscore`, `testament`, `poised to`, `flywheel`, and unsupported uses of `at scale`.

Technical meanings remain valid. For example, financial leverage, address space, landscape orientation, wallet unlocking, or robustness as a defined technical property.

## Patterns to remove

Remove or rewrite the following.

- "It's not X, it's Y.", including the colon form "Not X: Y."
- "This isn't just X."
- "More than a platform."
- "Not merely X."
- "The real X is Y."
- "At its core."
- "The real question is."
- "Here's what you need to know."
- "Let's dive in."
- "In today's rapidly evolving world."
- "It is important to note."
- "Everything changes."
- "Let that sink in."
- "Read that again."
- "The future is here."
- "That's the unlock."
- Fake punchiness such as "One platform. Infinite possibilities.", including two-beat labels like "Strong demand, weak funnel"
- Label-colon setups such as "Hot take:", "Data point:", "The catch:", "The ask:"
- Manufactured importance or significance
- Hollow benefit claims without explaining the mechanism
- Decorative clauses ending in "highlighting," "underscoring," "demonstrating," or "ensuring"
- Vague claims attributed to "experts," "industry observers," or unnamed reports
- Forced groups of three
- Repetitive paired contrasts
- Meaningless "from X to Y" constructions
- Corporate noun piles
- Excessive hedging, meaning stacked qualifiers like "may potentially help to" (the opposite failure, defending the argument in advance, is under "Pitch register")
- Repetitive paragraph structures
- Identical sentence rhythms
- Unnecessary introductions
- Redundant conclusions
- Fake informality
- Imaginary anecdotes or personal experiences
- Excessive bolding
- Emoji headings
- Unnecessary title case
- Headings followed by a sentence that merely repeats the heading

## Style

Prefer these choices.

- Clear subjects and active verbs
- Simple constructions such as "is," "has," and "does"
- Specific explanations over abstract benefit claims
- Natural variation in sentence and paragraph length
- Paragraph breaks when copy becomes dense
- Direct explanations of who does what and why it matters
- Technical language when it is the correct language
- One strong final version rather than several drafts

Do not intentionally add grammar mistakes, slang, swearing, or awkward phrasing to make the text appear human.

## Process

1. Review every accessible text element, including headings, body copy, labels, captions, tables, charts, footnotes, calls to action, and footer text.
2. Rewrite any AI-sounding sections while preserving meaning.
3. Run a second pass for em dashes, reveal colons and semicolons, missing Oxford commas, spaces around forward slashes, banned vocabulary, manufactured contrasts, filler, repetitive rhythms, and unexplained data dumps. For replies, also check that the text isn't promotional or data-heavy.
4. Read the headings on their own, then any line that opens or closes a section. Fix slogan headings, defend-in-advance asides, confidence that lives only in the wording, trailing cadence, and refrains.
5. Compare the rewrite with the original for factual drift.
6. Ask internally: "What still makes this sound AI-generated?"
7. Fix any remaining issues.
8. Return one polished final version.

Do not claim that the text is guaranteed to evade AI detectors. The goal is clear, natural writing with a credible human voice.
