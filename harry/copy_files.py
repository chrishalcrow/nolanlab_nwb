import subprocess
import pandas as pd
from pathlib import Path

from argparse import ArgumentParser
active_projects_folder = Path('/run/user/1000/gvfs/smb-share:server=cmvm.datastore.ed.ac.uk,share=cmvm/sbms/groups/INCR-NolanLab/ActiveProjects/')

parser = ArgumentParser()

parser.add_argument("mouse", type=int)
parser.add_argument("day", type=int)
parser.add_argument("session_type", type=str)
parser.add_argument("--do_ephys", action='store_true', default=False)

parsed_args = parser.parse_args()

mouse = parsed_args.mouse
day = parsed_args.day
session_type = parsed_args.session_type
do_ephys = parsed_args.do_ephys

# where to put the files - will delete after the conversion has been run
temp_folder = Path(f'/home/nolanlab/fromgit/nolanlab_nwb/harry/temp/sub-{mouse}_day-D{day}_typ-{session_type}')

harry_filepaths = pd.read_csv('/home/nolanlab/fromgit/nolanlab_nwb/harry/resources/harry_filepaths.csv')

# copy ephys

ephys_filepath = harry_filepaths.query(f'mouse == {mouse} & day == {day} & session == "{session_type}"')['filepath'].values[0]
abs_ephys_path = active_projects_folder / ephys_filepath

if do_ephys:

    try:
        subprocess.run(["rsync", "-av", "--exclude=channel_sync.zarr***", "--exclude=recording.zarr***", "--exclude=processed***", str(abs_ephys_path) + '/', temp_folder], check=True)
    except subprocess.CalledProcessError as e:
        print(f"An error occurred: {e}")

else:
    subprocess.run(["cp", abs_ephys_path / f'M{mouse}_D{day}_side_capture.csv', temp_folder], check=True)


abs_analyzer_path = active_projects_folder / f"Chris/Cohort12/derivatives_for_split_analyzers/M{mouse}/D{day}/{session_type.lower()}/kilosort4/sub-M{mouse}_ses-D{day}_typ-{session_type}_srt-kilosort4_analyzer.zarr"
if not abs_analyzer_path.is_dir():
    abs_analyzer_path = active_projects_folder / f"Chris/Cohort12/derivatives_for_split_analyzers/M{mouse}/D{day}/{session_type.lower()}/kilosort4/sub-M{mouse}_ses-D{day}_typ-MCVR1_srt-kilosort4_analyzer.zarr"
    
try:
    subprocess.run(["cp", "-rp", abs_analyzer_path, temp_folder / abs_analyzer_path.name], check=True)
except subprocess.CalledProcessError as e:
    print(f"An error occurred: {e}")

# rename video file
# subprocess.run(["mv",str(temp_folder / f"sub-{mouse}_day-{day}_ses-{session_type}_video.avi"), str(temp_folder / f"sub-M{mouse}_ses-D{day}{session_type}_video.avi")])


datastore_derivatives_path = active_projects_folder / f'Chris/Cohort12/derivatives/M{mouse}/D{day}/{session_type.lower()}'
if not datastore_derivatives_path.is_dir():
    datastore_derivatives_path = active_projects_folder / f'Chris/Cohort12/derivatives/M{mouse}/D{day}/vr_multi_context'


if 'OF' in session_type:
    
    dlc_file = list(
        (datastore_derivatives_path / 'dlc').glob(
            f'*DLC_Resnet50_of_cohort12Oct30shuffle1_snapshot_200.csv'
        )
    )[0]

    try:
        subprocess.run(["cp", dlc_file, temp_folder], check=True)
    except subprocess.CalledProcessError as e:
        print(f"An error occurred: {e}")

if 'VR' in session_type:

    lick_path = datastore_derivatives_path / 'licks' / 'lick_mask.csv'
    pupil_path = (
                    datastore_derivatives_path
                    / 'pupil_dilation'
                    / f'M{mouse}_D{day}_side_captureDLC_Resnet50_vrJan24shuffle1_snapshot_200.csv'
                )
    
    try:
        subprocess.run(["cp", lick_path, temp_folder], check=True)
        subprocess.run(["cp", pupil_path, temp_folder], check=True)
    except subprocess.CalledProcessError as e:
        print(f"An error occurred: {e}")
