# Contributing

Use synthetic signals for examples and bug reports. Never attach a private recording, exported report, personal listening note, signed URL or trace from a real singer. A report can contain the full audio and video even when its filename ends in HTML.

When a measurement changes, describe its unit, sample window, assumptions and a case where it fails. Show the listener what to replay. For rendering changes, check both languages on a short synthetic clip. For report changes, exercise deep and compact modes, missing contours, long inputs and the tail of playback.

Install the requirements for both skills and put FFmpeg and ffprobe on PATH. From the repository root run

```sh
python -m unittest discover -s tests -v
```

Keep each skill installable on its own. Version tags use the forms `vocal-scope-vX.Y.Z` and `song-performance-report-vX.Y.Z`. Only tag the skill whose release changes.

## 中文

请使用合成信号复现问题。提交前检查文件名、截图、日志与 Git 暂存区。不要上传任何人的原声、演唱画面、声纹或内嵌媒体的报告。修改测量方法时，注明单位、取样窗口、适用范围和反例，附一段可以复现的操作。
