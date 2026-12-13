import base64
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import wave

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"


class CreatorProjects(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.work = Path(temp.name)

    def create(self, dest, *args, check=True):
        return subprocess.run([sys.executable, "-I", SCRIPTS / "new_project.py",
                               dest, *args], capture_output=True, text=True, check=check)

    def prepare(self, project, faces=()):
        """Minimal prepared timeline, independent of camera, model or network."""
        src = project / "src"
        src.mkdir()
        (src / "keeps.json").write_text(json.dumps({"keeps": [[0, 8]], "voice_end": 7.0}))
        (src / "face.json").write_text(json.dumps(faces))
        segment = {"text": "看看纹理", "words": [{"word": "看看纹理", "start": 1, "end": 3}]}
        (src / "asr.json").write_text(json.dumps({"segments": [segment]}))
        (project / "hf/compositions").mkdir(parents=True)
        grain = project / "hf/assets/look/grain.png"
        grain.parent.mkdir(parents=True)
        # Reuse a valid local texture so this generator check needs only Python's stdlib.
        grain.write_bytes(base64.b64decode(
            "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8"
            "/x8AAwMCAO+aZFoAAAAASUVORK5CYII="))

    def generate(self, project, script="build.py", check=True):
        return subprocess.run([sys.executable, "-I", SCRIPTS / script], cwd=project,
                              text=True, capture_output=True, check=check)

    def test_original_uses_the_existing_template_and_channel(self):
        dest = self.work / "原版"
        self.create(dest)
        self.assertEqual((dest / "spec.py").read_bytes(), (ROOT / "templates/spec_template.py").read_bytes())
        self.assertFalse((dest / "PROFILE.md").exists())
        self.prepare(dest, [{"t": 0.0, "cx": 0.5, "cy": 0.4, "h": 0.2}])
        self.generate(dest)
        self.assertIn('id="bgm"', (dest / "hf/index.html").read_text())
        self.assertIn("看看纹理", (dest / "hf/compositions/captions.html").read_text())
        self.assertIn("benchmark shape", self.generate(dest, "pace.py").stdout)

    def test_existing_project_and_invalid_profile_are_preserved(self):
        dest = self.work / "old project"
        dest.mkdir()
        (dest / "spec.py").write_text("# my edit")
        self.assertNotEqual(self.create(dest, "--profile", "field-notes", check=False).returncode, 0)
        self.assertEqual((dest / "spec.py").read_text(), "# my edit")
        other = self.work / "new"
        self.assertNotEqual(self.create(other, "--profile", str(dest), check=False).returncode, 0)
        self.assertFalse(other.exists())

    def test_custom_profile_is_a_portable_independent_copy(self):
        style = self.work / "my style"
        shutil.copytree(ROOT / "profiles/field-notes", style)
        (style / "scenes.py").write_text("CSS = '.custom-scene { opacity: 1; }'")
        (style / "raw.mov").write_bytes(b"private")
        dest = self.work / "new project"
        self.create(dest, "--profile", str(style))
        (style / "PROFILE.md").write_text("A later revision")
        self.assertNotEqual((dest / "PROFILE.md").read_text(), (style / "PROFILE.md").read_text())
        self.assertFalse((dest / "raw.mov").exists())
        self.prepare(dest)
        self.generate(dest)
        self.assertIn(".custom-scene", (dest / "hf/compositions/ch1.html").read_text())
        self.assertIn((dest / "styles/captions.css").read_text(), (dest / "hf/compositions/captions.html").read_text())
        self.assertNotIn('id="bgm"', (dest / "hf/index.html").read_text())
        self.assertIn("Profile review", self.generate(dest, "pace.py").stdout)
        with (dest / "spec.py").open("a") as spec:
            spec.write('\nMODES = [(0.0, "PIP_TR")]\n')
        result = self.generate(dest, check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("No tracked face", result.stderr)

    def test_audio_helpers_work_with_codex_and_legacy_skill_layouts(self):
        skills = self.work / "shared skills #1"
        env = dict(os.environ, THAE_SKILLS_DIR=str(skills))
        env.pop("MEDIA_USE_AUDIO", None)
        legacy = skills / "hyperframes-audio/scripts/carve.mjs"
        current = skills / "media-use/audio/scripts/carve.mjs"
        legacy.parent.mkdir(parents=True)
        legacy.touch()
        resolve = ["node", SCRIPTS / "skill-path.mjs", "media-use/audio/scripts/carve.mjs",
                   "hyperframes-audio/scripts/carve.mjs"]
        self.assertEqual(subprocess.check_output(resolve, env=env, text=True).strip(), str(legacy))
        current.parent.mkdir(parents=True)
        current.touch()
        self.assertEqual(subprocess.check_output(resolve, env=env, text=True).strip(), str(current))
        lib = current.parent / "lib/heygen.mjs"
        lib.parent.mkdir()
        lib.write_text("export const heygenAuthHeaders = () => ({}), heygenMessage = String, downloadTo = () => {};"
                       "export const searchSounds = async () => [{name:'Local test',duration:8}];")
        output = subprocess.check_output(["node", SCRIPTS / "bgm.mjs", "ambient"], env=env, text=True)
        self.assertIn("Local test", output)

    def test_silent_scene_keeps_its_full_duration_without_invented_speech(self):
        dest = self.work / "ambient"
        self.create(dest, "--profile", "field-notes")
        self.prepare(dest)
        src = dest / "src"
        (src / "silences.txt").write_text("S 0\nE 2 2\n")
        (src / "asr.json").write_text('{"segments":[]}')
        with wave.open(str(src / "audio48k.wav"), "wb") as wav:
            wav.setparams((1, 2, 48000, 0, "NONE", ""))
            wav.writeframes(bytes(2 * 48000 * 2))
        self.generate(dest, "cuts.py")
        timeline = json.loads((src / "keeps.json").read_text())
        self.assertEqual(timeline["keeps"], [[0, 2]])
        self.assertIsNone(timeline["voice_end"])
        self.generate(dest)
        self.assertNotIn('class="clip cg"', (dest / "hf/compositions/captions.html").read_text())

    def test_silent_master_skips_undefined_loudness_gain(self):
        data = {"input_i": "-inf", "input_tp": "-inf", "input_lra": "0",
                "input_thresh": "-70", "target_offset": "inf"}
        process = subprocess.run([sys.executable, "-I", SCRIPTS / "audio/loudnorm_filter.py", "-14.5", "-1.5", "11"],
                                 input=json.dumps(data), capture_output=True, text=True, check=True)
        self.assertEqual(process.stdout.strip(), "aresample=48000")
