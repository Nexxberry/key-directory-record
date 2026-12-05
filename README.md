# Nexxberry key directory record

A public, independent record of **Nexxberry's key directory**: the list of
every account's public encryption key that Nexxberry phones check before
trusting a key.

## What's here

- **`roots.txt`**: one line per version of the directory: its number, its
  fingerprint (a 64-character code), and when this record checked it.
- **`vrf-public-key.txt`**: the directory's public key. The Nexxberry app
  has the same key built in and rejects any other; every run here checks
  the server still uses it.
- **`checker/`**: a small program that confirms the directory only ever
  *added* keys between two versions, never changed or removed one. All of
  the checking is done by Meta's open-source
  [`akd`](https://github.com/facebook/akd) library (the one behind
  WhatsApp's key transparency, audited by NCC Group in 2023).
- **`tools/record.py`** and **`.github/workflows/record.yml`**: every hour,
  GitHub fetches the newest versions from `https://api.nexxberry.com`, makes
  sure every fingerprint already recorded here is unchanged, runs the
  checker over the new versions, and adds them to `roots.txt`. If anything
  doesn't match, the run fails and opens an issue here.

## What's not here

No PINs, names, messages or keys. Inside the directory, PINs are hidden by
a VRF (a keyed scramble), so the fingerprints reveal nothing about who is in
it. Nexxberry's app and server code are not in this repository.

## Why it's public

So nobody has to take Nexxberry's word for it. GitHub keeps the history of
this file, and anyone can rerun the same check:

```
cargo build --release --manifest-path checker/Cargo.toml
python3 tools/record.py
```
