# Decisions: builds and merging

**2026-12-21, the repository is public.** Decided by the person. So GitHub runs the fast checks on every pull request for free, and the `secrets` check looks for private details. There is no open-source licence: that is a separate choice of the person.

**2026-12-21, GitHub's own building blocks are pinned to an exact commit** in the workflows, so nobody can change them under us.

**2026-12-21, packs and playable versions stay out of GitHub.** Releases and the files of GitHub's checks can be downloaded by others, and publishing the game needs the person's yes. So packs and builds are kept in the project's shared folder.

**2026-12-21, pull requests that are ready together are tested together** on top of main, then merged one by one. Afterwards main must hold exactly the files that were tested.
