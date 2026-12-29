"""팀원 3의 프레임 쌍을 보관하고 기존 G1 학습 진입점으로 전달한다."""

import argparse
import json
import os
import shutil
import stat
import subprocess
import sys
from datetime import datetime
from pathlib import Path, PurePosixPath
from tempfile import mkdtemp
from zipfile import BadZipFile, ZipFile

from human_motion_analysis.g1_reference import sha256


def desktop_available() -> bool:
    """사용 가능한 데스크톱과 OpenGL 컨텍스트를 보이지 않는 창으로 확인한다."""
    if not (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
        return False
    import glfw

    # 자동 선택에 실패하면 헤드리스 실행을 쓰므로 사전 확인의 경고는 표시하지 않는다.
    previous_callback = glfw.set_error_callback(lambda *_: None)
    try:
        if not glfw.init():
            return False
        glfw.window_hint(glfw.VISIBLE, glfw.FALSE)
        window = glfw.create_window(1, 1, "MuJoCo display check", None, None)
        if not window:
            return False
        glfw.destroy_window(window)
        return True
    finally:
        glfw.terminate()
        glfw.set_error_callback(previous_callback)


def resolve_live_viewer(requested: bool | None) -> bool:
    """자동 모드에서는 데스크톱을 확인하고 명시한 창 모드가 불가능하면 알린다."""
    if requested is False:
        return False
    available = desktop_available()
    if requested is True and not available:
        raise ValueError(
            "MuJoCo 창을 열 수 없습니다. 데스크톱 연결을 확인하거나 --headless를 쓰세요."
        )
    return available


def archive_path(name: str) -> PurePosixPath:
    """ZIP 안의 파일을 지정하는 정상적인 상대 경로인지 검사한다."""
    path = PurePosixPath(name)
    if not path.parts or path.is_absolute() or ".." in path.parts or "\\" in name:
        raise ValueError(f"ZIP 안의 상대 경로가 올바르지 않습니다: {name}")
    return path


def stage_zip_pair(source: Path, intake: Path, workspace: Path) -> Path:
    """ZIP에서 구간 쌍과 연결된 NPZ만 읽고 학습용 JSON의 경로를 연결한다."""
    with ZipFile(source) as archive:
        pairs = [
            entry
            for entry in archive.infolist()
            if PurePosixPath(entry.filename).name == "match_pair.json" and not entry.is_dir()
        ]
        if len(pairs) != 1 or stat.S_ISLNK(pairs[0].external_attr >> 16):
            raise ValueError("ZIP에 일반 파일 match_pair.json 한 개가 필요합니다.")
        pair_path = archive_path(pairs[0].filename)
        raw_pair = archive.read(pairs[0])
        (intake / "original-match_pair.json").write_bytes(raw_pair)
        pair = json.loads(raw_pair)
        if not isinstance(pair, dict) or not isinstance(pair.get("g1"), dict):
            raise ValueError("match_pair.json에 g1 객체가 필요합니다.")

        # 동봉 참조가 있으면 지정한 파일 하나만 풀고 원본 JSON은 그대로 보존한다.
        if "reference" in pair["g1"]:
            locator = pair["g1"]["reference"]
            if not isinstance(locator, dict) or not isinstance(locator.get("path"), str):
                raise ValueError("g1.reference에 ZIP 안의 NPZ 상대 경로가 필요합니다.")
            relative = archive_path(locator["path"])
            member_name = (pair_path.parent / relative).as_posix()
            members = [entry for entry in archive.infolist() if entry.filename == member_name]
            if (
                relative.suffix.lower() != ".npz"
                or len(members) != 1
                or members[0].is_dir()
                or stat.S_ISLNK(members[0].external_attr >> 16)
            ):
                raise ValueError(f"ZIP에 지정한 일반 NPZ 파일 한 개가 필요합니다: {member_name}")
            target = intake / "reference.npz"
            with archive.open(members[0]) as stream, target.open("xb") as output:
                shutil.copyfileobj(stream, output)
            if sha256(target) != locator.get("sha256"):
                raise ValueError("동봉한 G1 참조 NPZ의 SHA-256이 구간 쌍과 일치하지 않습니다.")
            locator["path"] = target.relative_to(workspace).as_posix()
            raw_pair = (json.dumps(pair, ensure_ascii=False, indent=2) + "\n").encode()

    staged_pair = intake / "match_pair.json"
    staged_pair.write_bytes(raw_pair)
    return staged_pair


def execute(args: argparse.Namespace, workspace: Path) -> int:
    """원본을 복사한 뒤 기존 직접 제어·PPO 실행을 호출하고 상태를 기록한다."""
    source = args.source.expanduser().resolve(strict=True)
    if not source.is_file() or source.suffix.lower() not in {".json", ".zip"}:
        raise ValueError("팀원 3의 구간 쌍 JSON 또는 인계 ZIP을 지정합니다.")
    config = (workspace / args.config).resolve(strict=True)
    base = workspace / "data/g1/team3"
    base.mkdir(parents=True, exist_ok=True)
    started = datetime.now().astimezone()
    intake = Path(mkdtemp(prefix=started.strftime("%Y%m%d-%H%M%S-"), dir=base))
    output = workspace / "outputs/g1_tracking/team3" / intake.name
    original = intake / f"source{source.suffix.lower()}"
    record_file = intake / "intake.json"
    record = {
        "run_id": intake.name,
        "started_at": started.isoformat(),
        "input_filename": source.name,
        "archived_input": str(original.relative_to(workspace)),
        "output": str(output.relative_to(workspace)),
        "config_sha256": sha256(config),
        "timesteps": args.timesteps,
        "viewer_mode": {None: "auto", True: "live", False: "headless"}[args.live],
        "status": "receiving",
    }
    print(f"입력 보관 폴더 {intake.relative_to(workspace)}", flush=True)
    print(f"결과 폴더 {output.relative_to(workspace)}", flush=True)
    try:
        # 받은 원본은 이동하거나 수정하지 않고 해시를 대조한 사본을 사용한다.
        source_hash = sha256(source)
        shutil.copyfile(source, original)
        record["input_sha256"] = sha256(original)
        if record["input_sha256"] != source_hash:
            raise ValueError("받은 파일과 보관 사본의 SHA-256이 일치하지 않습니다.")
        pair = (
            stage_zip_pair(original, intake, workspace) if original.suffix == ".zip" else original
        )
        record["staged_pair_sha256"] = sha256(pair)
        command = [
            sys.executable,
            "-u",
            "-m",
            "human_motion_analysis.g1_tracking",
            "--config",
            str(config),
            "--match-pair",
            str(pair),
            "--out",
            str(output),
            "--timesteps",
            str(args.timesteps),
        ]
        live = resolve_live_viewer(args.live)
        record["live_viewer"] = live
        print("MuJoCo 창을 열어 실행합니다." if live else "화면 없이 실행합니다.", flush=True)
        if live:
            command.append("--live")
        record.update(status="running", command=command)
        record_file.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n")

        # 학습 진입점 자체의 입력 검증과 직접 제어 통과 조건을 그대로 적용한다.
        with (
            (intake / "pipeline.log").open("w", encoding="utf-8") as log,
            subprocess.Popen(
                command,
                cwd=workspace,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
            ) as process,
        ):
            assert process.stdout is not None
            for line in process.stdout:
                log.write(line)
                log.flush()
                print(line, end="", flush=True)
            code = process.wait()
        record.update(status="completed" if code == 0 else "failed", exit_code=code)
        return code
    except (OSError, ValueError, BadZipFile) as error:
        record.update(status="failed", error=str(error), exit_code=1)
        print(f"입력 처리 중단: {error}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        record.update(status="interrupted", exit_code=130)
        return 130
    finally:
        record["finished_at"] = datetime.now().astimezone().isoformat()
        record_file.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n")
        print(f"인계 기록 {record_file.relative_to(workspace)}", flush=True)


def main() -> None:
    """인계 파일, 선택 설정, CPU 학습량을 CLI에서 받는다."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="팀원 3의 deck12-v1 JSON 또는 인계 ZIP")
    parser.add_argument(
        "--config",
        type=Path,
        default=Path("configs/g1_tracking_handoff.toml"),
        help="제어 관절과 학습 설정 TOML",
    )
    parser.add_argument("--timesteps", type=int, default=1024, help="PPO 학습 스텝 (기본 1024)")
    viewer = parser.add_mutually_exclusive_group()
    viewer.add_argument("--live", action="store_true", dest="live", help="MuJoCo 창을 엽니다.")
    viewer.add_argument(
        "--headless", action="store_false", dest="live", help="화면 없이 실행합니다."
    )
    parser.set_defaults(live=None)
    args = parser.parse_args()
    if args.timesteps <= 0:
        parser.error("학습 스텝은 양수여야 합니다.")
    try:
        code = execute(args, Path.cwd())
    except (OSError, ValueError) as error:
        parser.exit(1, f"실행을 시작하지 못했습니다: {error}\n")
    raise SystemExit(code)


if __name__ == "__main__":
    main()
