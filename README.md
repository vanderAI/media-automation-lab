# Media Automation Lab

Validate an edit decision list against source frame counts, export caption cues, and verify that a local preview has the planned frame rate and frame count. A synthetic example makes each check inspectable without sharing the pilot’s media.

## Run the example

Python 3.9 or later is sufficient for the export. FFmpeg and ffprobe are needed for the preview check and integration test.

```sh
python3 -B check_timeline.py examples/timeline.json
python3 -B -m unittest -v
```

The example describes 48 frames from two source ranges at 24 fps and exports three SRT cues. The test suite also generates a two-second color clip in a temporary directory, verifies its decoded frame count and reported average frame rate, then checks that mismatches fail. To check a separately rendered local file, add `--preview path/to/preview.mkv` to the export command.

```mermaid
flowchart LR
  S[Source frame counts] --> E[Versioned edit decisions]
  E --> V[Range and caption checks]
  V --> C[SRT export]
  P[Local preview] --> F[ffprobe frame count and rate]
  F --> V
```

## Evidence and scope

The [Voice CRM video demonstration](https://github.com/vanderAI/vapi-voice-crm#video-demonstration) is a related production. It used a versioned scene map, Remotion for presentation, and Python, FFmpeg and ffprobe for assembly and quality checks.

The November 2026 private pilot used Python with FFmpeg and ffprobe for media inventory and technical QA. It also used a versioned edit decision list and Remotion 4.0.534 with TypeScript for rendering. The R02 technical gate records 66 passing caption DOM checks covering two styles. It required human creative and semantic review. The October Instagram experiment design is related background. Its execution and outcomes were outside the pilot’s scope.

Mohammad Mazloom directed the project. The Python script and sample are new portfolio tooling prepared with AI assistance and informed by the historical workflow. Frame ranges are half-open, and output positions are calculated by concatenating source spans. The script checks caption timing and local preview conformance. Caption placement and speech alignment require review of the edited media. The generated clip tests the preview verifier independently of the edit renderer.

## License

The original review code, text and synthetic cues are covered by the [Portfolio Evaluation License](LICENSE). FFmpeg and ffprobe are separately installed tools. Their distribution terms apply to the build you use.
