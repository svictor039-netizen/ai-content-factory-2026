# GitHub Publication Checklist

Чеклист перед публикацией репозитория **AI Content Factory 2026** на GitHub.

## Before publishing

* [ ] `.env` is not committed
* [ ] `output/latest_run` is not committed
* [ ] `assets/avatar.png` is not committed
* [ ] generated mp4/mp3/wav files are not committed
* [ ] `README.md` is ready
* [ ] `PROJECT_DESCRIPTION.md` is ready
* [ ] `HOMEWORK_REPORT.md` is ready
* [ ] `SCREENSHOTS_CHECKLIST.md` is ready
* [ ] Claude skill exists (`.claude/skills/ai-content-factory/SKILL.md`)
* [ ] validation passes (`python scripts\validate_output.py output\latest_run`)

## Required screenshots

Save screenshots to `images/` before final GitHub commit:

1. Project opened in Cursor.
2. Terminal command running `make_news_video.py`.
3. Terminal validation result.
4. `output/latest_run` folder.
5. `video.mp4` opened in player.
6. `frames` folder with PNG files.
7. `content_package.json` opened.
8. `report.md` opened.
9. `script.txt` opened.
10. `audio/voiceover.mp3` visible.
11. `README.md` preview.
12. `.claude/skills/ai-content-factory/SKILL.md` opened.
13. GitHub repository page after publication.

## Suggested screenshot names

* `images/01_project_structure.png`
* `images/02_run_command.png`
* `images/03_validation_ok.png`
* `images/04_output_latest_run.png`
* `images/05_video_player.png`
* `images/06_frames.png`
* `images/07_content_package.png`
* `images/08_report.png`
* `images/09_script_txt.png`
* `images/10_audio_file.png`
* `images/11_readme_preview.png`
* `images/12_claude_skill.png`
* `images/13_github_repo.png`

## Final homework answer

After GitHub publication, submit only the repository link in the homework field.

## Privacy reminders

* Do not upload `.env` or API keys in screenshots.
* Personal avatar (`assets/avatar.png`) stays local — not in git.
* Generated media in `output/` stays local — not in git.
