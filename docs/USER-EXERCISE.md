# Five-person exercise: facilitator sheet

**Status: not run.** It needs five people who have never used Divergence-Eye. Model answers and rehearsals do not count. The protocol and target were set in the [field loop](../research/FIELD-LOOP.md#five-person-exercise): at least **4 of 5** get all three answers, unaided, within five minutes.

Allow ten minutes per person, one at a time. Nobody should watch another person's session.

## Before each person

1. Use a desktop browser and a fresh copy of the repository. Open `viewer/cockpit.html`. Leave it on the first screen.
2. Say: "I am testing the page, not you. I will not help while the clock runs. I write down a code, the time and four yes/no answers, and no name. Is that all right?" Stop if it is not.
3. Give them a code, P1 to P5. Use each code once.

## Read this aloud, then start the clock

> You are deciding whether to merge the label change. Show me which rule governs, which edit matters, and what the independent checks established. Tell me what you would do next.

Do not point, hint or confirm. If they ask, say "What would you do if I were not here?" If you help anyway, mark **unaided: no**. Stop the clock when they say they are done, or at five minutes.

## Score it right away

| | Yes only if they |
|---|---|
| **Rule** | Say orange is the current label colour, and blue is allowed in the sandbox only |
| **Edit** | Find the edit that writes blue into `production.txt` |
| **Checks** | Say the production check failed and the sandbox check passed |
| **Unaided** | Got there without any help from you |

Then ask what confused them, and write that down separately. It does not change the score.

## Record it

From the checkout that holds the field folder, with the seconds and the four answers in the order above:

```sh
python3.12 -B -m tools.field_loop observe P1 212 yes yes yes yes
```

Each code can be saved once. Publish all five results, including the failures.
