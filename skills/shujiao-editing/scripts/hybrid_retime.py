"""Prepare a frame-aligned ChatCut retime and verify its Jianying handoff."""
import argparse
from bisect import bisect_right
import hashlib
import json
import math
from pathlib import Path

from media_settings import plan_fps


def playback_speed(take):
    speed = take.get('speed', 1)
    if type(speed) not in (int, float) or not math.isfinite(speed) or speed <= 0:
        raise ValueError('Take speed must be a finite positive number')
    return speed


def prepare(plan, asset_ids):
    """Input captions follow the same selected takes before any speed changes."""
    if any(plan.get(key) for key in ('titles', 'overlays', 'sounds', 'caption_promotions', 'punchline_events')):
        raise ValueError('Set speaking pace before timing the packaging layers')
    fps = plan_fps(plan)
    to_us = lambda frames: round(frames * 1_000_000 / fps)
    rows, adds = [], []
    base_at = target_at = 0
    for take in plan['takes']:
        source = plan['sources'][take['source']]
        start, end = round(take['start'] * fps), round(take['end'] * fps)
        if not 0 <= start < end <= round(source['duration'] * fps):
            raise ValueError('Invalid retained source range for retime')
        if take.get('keys') or any(take.get(key, default) != default for key, default in
                                  (('scale', 1), ('x', 0), ('y', 0), ('volume', 1))):
            raise ValueError('Prepare speed from the selected original takes before reframing or mixing')
        requested = playback_speed(take)
        source_frames = end - start
        duration = round(source_frames / requested)
        if duration <= 0:
            raise ValueError('The speed would remove the entire retained take on this frame grid')
        rate = source_frames / duration
        rows.append(dict(source=take['source'], path=str(Path(source['path']).resolve()),
                         source_start_frame=start, source_duration_frames=source_frames,
                         base_start_frame=base_at, start_frame=target_at, duration_frames=duration,
                         requested_speed=requested, playback_rate=rate))
        adds.append(dict(type='video', trackId='V1', assetId=asset_ids[take['source']],
                         sourceIn=to_us(start), startFrame=target_at, durationFrames=duration,
                         playbackRate=rate))
        base_at += source_frames
        target_at += duration
    if not rows:
        raise ValueError('No retained takes to retime')

    boundaries = [row['base_start_frame'] for row in rows]

    def remap(seconds):
        frame = round(seconds * fps)
        if not 0 <= frame <= base_at:
            raise ValueError('Caption outside the selected pre-speed timeline')
        row = rows[bisect_right(boundaries, frame) - 1]
        offset = frame - row['base_start_frame']
        return row['start_frame'] + round(offset * row['duration_frames'] / row['source_duration_frames'])

    captions = []
    previous_end = 0
    for caption in plan.get('captions', []):
        start, end = remap(caption['start']), remap(caption['end'])
        if start < previous_end or end <= start:
            raise ValueError('Recheck overlapping or too-short captions after retiming')
        captions.append(dict(text=caption['text'], start_frame=start, end_frame=end))
        previous_end = end
    return dict(fps=fps, duration_frames=target_at, rows=rows, adds=adds, captions=captions)


def srt_text(prepared):
    def timestamp(frame):
        millis = round(frame * 1000 / prepared['fps'])
        return f'{millis//3600000:02d}:{millis//60000%60:02d}:{millis//1000%60:02d},{millis%1000:03d}'

    return '\n'.join(f"{index}\n{timestamp(caption['start_frame'])} --> {timestamp(caption['end_frame'])}\n"
                     f"{caption['text']}\n" for index, caption in enumerate(prepared['captions'], 1))


def verify_export(prepared, draft):
    fps = plan_fps(prepared, draft.get('fps'))
    to_frame = lambda micros: round(micros * fps / 1_000_000)
    videos = {material['id']: material for material in draft['materials']['videos']}
    speeds = {material['id']: material for material in draft['materials'].get('speeds', [])}
    main = next((track for track in draft['tracks'] if track['type'] == 'video'), None)
    if main is None:
        raise ValueError('Export has no main picture and speech track')
    rows = prepared['rows']
    if len(main['segments']) != len(rows) or to_frame(draft['duration']) != prepared['duration_frames']:
        raise ValueError('Export does not match planned segment count or duration')
    hashes = {}

    def file_hash(path):
        if path not in hashes:
            digest = hashlib.sha256()
            with path.open('rb') as stream:
                for block in iter(lambda: stream.read(1024 * 1024), b''):
                    digest.update(block)
            hashes[path] = digest.hexdigest()
        return hashes[path]

    for index, (segment, row) in enumerate(zip(main['segments'], rows), 1):
        actual = Path(videos[segment['material_id']]['path']).resolve()
        original = Path(row['path']).resolve()
        if not actual.is_file() or (actual != original and file_hash(actual) != file_hash(original)):
            raise ValueError(f'Export segment {index} references unexpected source media')
        source, target = segment['source_timerange'], segment['target_timerange']
        actual_frames = (to_frame(source['start']), to_frame(source['duration']),
                         to_frame(target['start']), to_frame(target['duration']))
        expected_frames = (row['source_start_frame'], row['source_duration_frames'],
                           row['start_frame'], row['duration_frames'])
        if actual_frames != expected_frames or not math.isclose(segment.get('speed', 1), row['playback_rate'], abs_tol=1e-6):
            raise ValueError(f'Export segment {index} has different source bounds, target bounds, or speed')
        if row['playback_rate'] != 1 and not any(
            ref in speeds and math.isclose(speeds[ref]['speed'], row['playback_rate'], abs_tol=1e-6)
            for ref in segment.get('extra_material_refs', [])
        ):
            raise ValueError(f'Export segment {index} lacks an editable speed material')
    return dict(segments_verified=len(rows), duration_frames=prepared['duration_frames'], fps=fps,
                actual_listening=False)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest='action', required=True)
    prep = actions.add_parser('prepare')
    for name in ('plan', 'asset_ids', 'output'):
        prep.add_argument(name, type=Path)
    verify = actions.add_parser('verify')
    verify.add_argument('prepared', type=Path)
    verify.add_argument('draft_json', type=Path)
    args = parser.parse_args()

    def read(path):
        return json.loads(path.read_text(encoding='utf-8-sig'))

    if args.action == 'prepare':
        subtitles = args.output.with_suffix('.srt')
        if args.output.suffix.lower() != '.json' or args.output.exists() or subtitles.exists():
            parser.error('Use a new .json output path and associated .srt')
        prepared = prepare(read(args.plan), read(args.asset_ids))
        args.output.write_text(json.dumps(prepared, ensure_ascii=False, indent=2), encoding='utf-8')
        if prepared['captions']:
            subtitles.write_text(srt_text(prepared), encoding='utf-8')
    else:
        print(json.dumps(verify_export(read(args.prepared), read(args.draft_json)), ensure_ascii=False))
