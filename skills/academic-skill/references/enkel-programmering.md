# Readable code and small refactors

For algorithms, complexity, scientific computing and coursework, see [academic programming](academic-programming.md).

Establish what the code should do, what varies and what the assignment or project already fixes. In an existing project, follow the normal call path and see how neighbouring code obtains data, settings and state. Use the programming language and tools the course permits. Match the answer to the request for a hint, an example or a working change.

## Decide where each value belongs

| What the value represents | Where to get it |
| --- | --- |
| A measurable property such as screen width, item count or time remaining | Read or derive it from the existing object, collection, engine or dataset. |
| A choice that can vary by call, level or user | Use a parameter, an existing setting or level data. |
| A fixed rule or target shared across the project | Use a named constant with units or an existing enumeration. |
| A simple local value whose meaning is clear, such as the zero in `score = 0` | Keep the literal. |

Preserve current defaults when refactoring. Put settings where the project expects them. Add configuration when the value genuinely needs to change between environments, levels or runs. Equal numbers can represent independent rules and may need to change separately.

## Make and check the change

1. Use existing functions and standard library operations. Express variation with a calculation, loop or small lookup table where appropriate. Keep straightforward branches for genuine choices.
2. Name values for their meaning and units. Consolidate repeated code when it follows the same rule. Extract a helper when it gives a reusable operation a clear name or makes it easier to test.
3. Run the normal entry point with typical input and one relevant change in input or settings. For refactors, compare results before and after with valid inputs, including older formats where compatibility matters.
4. Explain where to change a variable setting and what you tested. For a learner, show enough intermediate steps to try a variation.

For an explicit request to use Devin, follow the [optional Devin workflow](devin.md). Prepare a local preview first. Starting a potentially billable session requires the user's authorization for the specific brief, organization and budget.

## Pygame example

A player should start horizontally centred in the play area. Setting `player.x = 380` works for an 800-pixel area and a 40-pixel player. Use the existing rectangles to handle other sizes.

```python
play_area = screen.get_rect()
player.centerx = play_area.centerx
```

Start or restart at two screen sizes and check that the centres coincide both times. If the scene defines a play area inside the window, use that rectangle to account for margins or a sidebar.
