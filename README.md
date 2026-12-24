# OakFre

OakFre is an independent desktop media player project for Linux. It gives FFplay a separate, custom-branded control window for opening media, playing and pausing, stopping, seeking, and adjusting volume. The video itself opens in FFplay's SDL window.

OakFre does not depend on GNOME or KDE. Playback is provided by Debian's FFmpeg package; the control window uses Python's Tk interface.

## Debian 13

Install the runtime dependencies and desktop package:

```sh
sudo apt install ffmpeg python3 python3-tk
```

Build the package from a checkout:

```sh
sh packaging/build-deb.sh
sudo apt install ./dist/oakfre-player_1.0.4_all.deb
```

Launch **OakFre** from the applications menu, open a media file with it, or run:

```sh
oakfre-player /path/to/video.mkv
```

## Updating

The Debian package configures the signed OakFre APT repository. Update from a terminal with:

```sh
oakfre update
```

`oakfre upgrade` is an alias. You can also use APT directly:

```sh
sudo apt update
sudo apt upgrade oakfre-player
```

APT archive signing key fingerprint: `20B5 0240 4198 0854 B905 87E2 5798 A483 2699 AD76`.

Each published GitHub release updates the APT repository. Repository maintainers must configure the `APT_SIGNING_KEY` Actions secret with the private key matching the fingerprint above.

## Playback controls

- **Play/Pause** suspends and resumes FFplay.
- **Stop** closes the current playback window.
- **Seek** restarts playback at the selected position.
- **Volume** applies the selected level by restarting at the current position.

Seeking and duration display depend on FFprobe being able to read the media duration. Streams without a known duration can still play, but cannot be seeked in the control window.

## Development

Run the focused tests with:

```sh
python3 -m unittest discover -s tests -v
```

The package installs no vendored binaries and does not download executable code at runtime. It invokes the system-provided `ffmpeg`, `ffprobe`, and `ffplay`.

## Credits

The oak-and-flame icon concept and update workflow direction were provided by Patrick Hedden (`@py-oak`).
