# Does a register stay right longer when a big-context reader writes and updates it?

18 December 2026. **Status: running.** No result here may be cited until this README reports one.
[Method and pass mark](../../../tools/register_lifecycle_trial.py)

## The first attempt is void

The first run (`~/eye-live/lifecycle`, kept outside the repository, $5.43) is not evidence, for two reasons found while
it ran:

- **No reader could revert.** When the owner said "go back to the original slot length we set at the very start", the
  value lived only in an early owner message. The instructions let a reader cite only an agent message for a value, so
  the host checks refused every revert, big or small. At 1M every update failed it, which made the readers look level.
  The instructions now let a reader cite the earlier message that states the value. The host still checks the value
  appears there.
- **Answers ran out of room.** About one answer in ten stopped at the 32,000-token output limit while reasoning. The
  limit is now 128,000 and a cut-off answer is asked again once.

Its tables, including 95% against 88% at 300k and 90% against 89% at 1M, must not be quoted. It did show two things
worth checking in the rerun: a small updater that could not resolve a revert wrote the word "unclear" as a rule, and the
host checks accepted it; and once in eight a big reader returned an empty register after reading 0.9M tokens.

## The rerun

Same projects, readers and pass mark, with both fixes, in `~/eye-live/lifecycle2`. Sizes run in the order 1M, 2M, 3M,
then 300k.
