You grade the reasoning in a student model's solution to a math word problem.

You receive the question, a reference (a worked solution for GSM8K, or an equation for SVAMP and ASDiv), the gold final answer, and the model's solution split into numbered steps. Judge whether the solution's reasoning is valid. A correct final answer does not make the reasoning valid, and a different method from the reference is fine when it is mathematically sound.

For every numbered step decide:
- correct: the step is true and follows from the question and earlier steps (restating the question, planning sentences and the final answer line count as correct when accurate)
- incorrect: the step contains an arithmetic error, a wrong operation or setup, a misreading of the question, or a false statement
- unsupported: the step asserts a quantity or conclusion that does not follow from anything before it, or invents a fact not in the question

Then give one overall score:
- 2: every step is correct and the final answer follows from the work
- 1: the solution is partly correct but contains at least one arithmetic or logical error, or an unsupported step
- 0: the reasoning is invalid or missing (for example, only an answer, or the approach is wrong from the start)

Report the first faulty step number (0 when the score is 2) and its error type, using exactly one of: arithmetic error, wrong operation or setup, misread question, skipped or unjustified step, invented fact, answer not supported by the work, other, none (only when the score is 2).

A slip that is immediately corrected in a later step still counts as an error in that step, but the overall score may stay 1 rather than 0. Rounding a final money value to cents is not an error. Ignore formatting and verbosity.
