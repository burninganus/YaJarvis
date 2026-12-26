# Midi development and release procedure

The public fork is burninganus/YaJarvis. Keep main identical to newfpv/YaJarvis. Branch from custom for each change and target **custom** when opening a pull request in the fork. Never open a PR in the author's repository by default. Keep device data, exports, credentials, logs and recordings outside the checkout.

## Upstream

Use origin for the fork and upstream for https://github.com/newfpv/YaJarvis.git. A main-only fork can start custom at the exact installed release commit. Keep a complete history for merges.

1. Fetch both remotes. Fast-forward main to upstream/main only after checking that origin/main is an ancestor. Push only main to origin. Leave the upstream remote read-only.
2. Run `bash scripts/midi-upstream.sh check` to fetch upstream tags and simulate the latest numeric tag merge. An optional second argument selects a specific vX.Y.Z tag. A tag can exist before a release finishes. Confirm the upstream release and assets before promotion.
3. Fast-forward local custom from origin/custom. Run `bash scripts/midi-upstream.sh integrate vX.Y.Z` from a clean checkout. This creates integrate/vX.Y.Z and merges the exact tag there. On a conflict, review both versions and run git merge --continue after staging resolutions, or git merge --abort to abandon it.
4. Review the diff against custom, including changes to scripts and workflows. Run the tests and hardware checks below. Open a PR into custom and preserve merge ancestry. Do not squash an upstream integration. Only custom receives fork patches.

## Build and verification

Use Linux with Node 22.17+ or 24, npm, stable Rust, gcc, libclang, Zig 0.15.2, CMake, Ninja, zip, Python 3 and qemu-aarch64. Install Rust targets aarch64-unknown-linux-musl and armv7-unknown-linux-gnueabihf. The latter builds the on-device Midi recognizer. Use the root package lock and jarvis/Cargo.lock.

Run `bash scripts/midi-build.sh 1` for the first candidate of an upstream version. The last component is a positive integer. For instance 0.11.5.2 follows 0.11.5.1. The updater ignores strings after a dash, so suffix-only editions cannot be ordered. The script runs the workspace tests and creates a local ARM64 candidate under build/release. Rerun `python3 scripts/midi-verify.py 0.11.5.1` with the actual candidate version to check the archive and test the supervisor under QEMU. Use only builds you trust. Local checksums detect corruption and mismatched artifacts.

The fork build sets JARVIS_REPO through REPO. The core updater defaults to the fork, while official plugins still use newfpv. A previously saved nonempty update_repo overrides the default. Check the effective update source in the panel before enabling automatic installation. The setup and plugin workflows can use separate version numbers.

## Deployment and rollback

No build command deploys or publishes. Before the first trial, disable automatic core installation in the panel, confirm architecture and modules with core-info, and save a private backup of configuration plus the current verified release outside Git. Keep the existing SSH session available. Test on an idle station via the panel's manual core upload of jarvisd-arm64. Avoid changing companion binaries unless required.

Check the running version, panel, microphone, wake word, playback, interruption during speech, no false interruption in background noise, cancellation, calls after idle and a normal restart. Record the results privately. Do not publish failed candidates.

The supervisor restores the previous core if the candidate fails startup readiness. This does not undo later behavioural failures, configuration migrations or helper updates. If startup succeeds but voice regresses, upload the saved previously verified core through the panel with automatic installation still off. For loss of panel access, use the saved station installer and restore compatible settings from the private backup. Verify voice and update source again.

## Publishing

The inherited Tests workflow runs on pull requests. The release workflow publishes on a pushed version tag. Tag only a reviewed, tested custom commit after adding matching release notes in docs/releases/X.Y.Z.N.md. Use a single explicit tag such as v0.11.5.1. Never push all upstream tags. Verify the resulting release manifest and checksums, then test the exact published candidate before enabling automatic updates. Keep the main branch free of local release tags and custom code.
