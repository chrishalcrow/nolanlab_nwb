import subprocess
import os

from argparse import ArgumentParser
parser = ArgumentParser()
from pathlib import Path

parser.add_argument("mouse", type=int)
parser.add_argument("days", type=str)


mcvr_days = {
   # 22: [42,43,44,45,46],
    25: [26,27,28,29,30,31],
    26: [20,21,22,23,24],
    27: [25,27,28,29,30],
    28: [24,26,27,28,29],
    29: [24,26,27,28,29],
}

mcvr_days = {25: [30]}
# parsed_args = parser.parse_args()

# mouse = parsed_args.mouse
# days_string = parsed_args.days
# days = days_string.split(',')
# days = [int(day) for day in days]

do_ephys = True

for mouse, days in mcvr_days.items():
    for day in days:
        
        # # "normal" experiment
        # session_types = ['OF1', 'VR', 'OF2']
        # if mouse == 28 and day == 25:
        #     session_types = ['VR']
            
        session_types = ['MCVR']

        for session_type in session_types:
        
            # move into the folder
            temp_session_folder = f'/home/nolanlab/fromgit/nolanlab_nwb/harry/temp/sub-{mouse}_day-D{day}_typ-{session_type}'
            Path(temp_session_folder).mkdir(exist_ok=True)

            os.chdir('/home/nolanlab/fromgit/nolanlab_nwb/')
            
            if do_ephys:
                copy_files = f'uv run harry/copy_files.py {mouse} {day} {session_type} --do_ephys' 
            else:
                copy_files = f'uv run harry/copy_files.py {mouse} {day} {session_type}' 
            subprocess.run(copy_files.split(' '))
        
            rename_video = f'mv {temp_session_folder}/sub-{mouse}_day-{day}_ses-{session_type}_video.avi {temp_session_folder}/sub-M{mouse}_ses-D{day}{session_type}_video.avi'
            subprocess.run(rename_video.split(' '))

            os.chdir(temp_session_folder)
        
            # run the conversion
            if do_ephys:
                subprocess.run(['uv', 'run', '../../../harry/main.py', str(mouse), str(day), session_type, '--do_ephys'])
            else:
                subprocess.run(['uv', 'run', '../../../harry/main.py', str(mouse), str(day), session_type])
        
            # move file into DANDISET
            subprocess.run(['mv', f'/home/nolanlab/fromgit/nolanlab_nwb/harry/temp/sub-{mouse}_day-D{day}_typ-{session_type}/sub-M{mouse}_ses-D{day}{session_type}_ecephys+behavior.nwb', f'/home/nolanlab/fromgit/nolanlab_nwb/000MCVR/sub-M{mouse}/'])
            subprocess.run(['mv', f'/home/nolanlab/fromgit/nolanlab_nwb/harry/temp/sub-{mouse}_day-D{day}_typ-{session_type}/sub-M{mouse}_ses-D{day}{session_type}_video.avi', f'/home/nolanlab/fromgit/nolanlab_nwb/000MCVR/sub-M{mouse}/'])
        
            # delete copied files
            #subprocess.run(['rm', '-r', temp_session_folder])
