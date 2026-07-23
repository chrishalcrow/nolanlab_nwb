from neuroconv.datainterfaces import OpenEphysRecordingInterface
import pynwb
from uuid import uuid4
from pathlib import Path
import pandas as pd
from pynwb.file import Subject
from neuroconv.utils.dict import load_dict_from_file
from neuroconv.tools.spikeinterface import add_sorting_to_nwbfile
import numpy as np
import pynapple as nap
from datetime import datetime, UTC
from loadi_nolanlab.junji import JunjiExperiment
import shutil

import warnings
# Import the specific warning if it comes from a library, for example:
from sklearn.exceptions import InconsistentVersionWarning
from neuroconv.tools import configure_and_write_nwbfile

# Suppress only the InconsistentVersionWarning
warnings.filterwarnings("ignore", category=InconsistentVersionWarning)

resources_folder = Path('/home/nolanlab/fromgit/nolanlab_nwb/junji/resources')

active_projects_path = Path('/run/user/1000/gvfs/smb-share:server=cmvm.datastore.ed.ac.uk,share=cmvm/sbms/groups/INCR-NolanLab/ActiveProjects/')
experiment = JunjiExperiment(active_projects_path)

do_ephys = True

#for mouse, days in experiment.data_paths.items():
    #for day in days:

mice = ['2' , '2' , '2', '2' , '2' , '2', '5', '5' , '5' , '6', '6', '6', '7' , '8' ]
days = ['22', '29', '3', '33', '34', '9', '2', '30', '37', '1', '2', '3', '30', '24']
for mouse, day in zip(mice, days, strict=True):

        mouse = int(mouse)
        day = int(day)

        sessions = list(experiment.data_paths[str(mouse)][str(day)].keys())

        for session_type in sessions:
            
            temp_folder = Path('/home/nolanlab/fromgit/nolanlab_nwb/junji/temp')
            session = experiment.get_session(mouse, day, session_type)

            if do_ephys:

                # 1. Define your source (datastore) and local destination paths
                # (Replace these with your actual network/local paths)
                source_dir = experiment.containing_folder /  session.data_paths['ephys']
                local_ephys = temp_folder / "temp_rec" / Path(session.data_paths['ephys']).name

                # 2. Create the local folder if it doesn't exist
                
                if not local_ephys.is_dir():
                    local_ephys.mkdir()

                    # 4. Copy the "*_CH*" files
                    for file_path in source_dir.glob("*_CH*"):
                        shutil.copy(file_path, local_ephys / file_path.name)

                    settings_file = source_dir / "settings.xml"
                    shutil.copy(settings_file, local_ephys / settings_file.name)

                local_ephys_path = local_ephys

            mouse_folder = temp_folder / f'sub-J{mouse}'
            mouse_folder.mkdir(exist_ok=True)
            nwbfile_path = mouse_folder / f"sub-J{mouse}_ses-D{day}-{session_type}_ecephys+behavior.nwb"
            if nwbfile_path.is_file():
                continue

            
            time_str = session.get_path('ephys').name[-19:]
            print(time_str)
            start_time = datetime.strptime(time_str, '%Y-%m-%d_%H-%M-%S').replace(tzinfo=UTC).astimezone()

            # Load metadata
            metadata_path = resources_folder / "generic_metadata.yml"
            metadata = load_dict_from_file(file_path=metadata_path)
            #metadata = load_dict_from_file(file_path=metadata_path)
            metadata["NWBFile"]["session_description"] = (
                f"Mouse {mouse} on {day} of experiment. Session type is {session_type}."
            )
            metadata["NWBFile"]["identifier"] = str(uuid4())
            metadata["NWBFile"]["session_start_time"] = start_time

            # make initial nwbfile
            nwbfile = pynwb.NWBFile(**metadata["NWBFile"])

            mousedata_path = "/home/nolanlab/fromgit/nolanlab_nwb/junji/resources/mouse_data.csv"
            mouse_data = pd.read_csv(mousedata_path).query(f'mouse_id == {mouse}')

            mouse_type = mouse_data

            mouse_description = f"Mouse J{mouse}. Note: weight is estimated."
            mouse_genotype = mouse_data['type'].values[0]
            mouse_strain = "Seaside"

            subject = Subject(
                subject_id= 'J' + str(mouse_data['mouse_id'].values[0]),
                date_of_birth=datetime.strptime(mouse_data["dob"].values[0], "%d-%b-%y")
                .replace(tzinfo=UTC)
                .astimezone(),
                description=mouse_description,
                strain = mouse_strain,
                genotype=mouse_genotype,
                weight=str(mouse_data["weight"].values[0] / 1000) + " kg",
                sex=mouse_data["sex"].values[0],
                species="Mus musculus",
            )
            nwbfile.subject = subject

            #########
            # EPHYS #
            #########

            if do_ephys:

                try:

                    recording_path = local_ephys_path
                    recording_si = session.get_ephys(local_path=local_ephys_path)

                    # raw recording
                    recording_interface = OpenEphysRecordingInterface(recording_path, stream_name='Signals CH', es_key="raw")
                    recording_interface.set_aligned_starting_time(-recording_si.get_start_time())
                    recording_interface.add_to_nwbfile(nwbfile)

                    channel_locations = recording_si.get_channel_locations()

                    nwbfile.electrodes.add_column(data=np.array(channel_locations[:,0], dtype=float), name="rel_x", description="x coordinate used for sorting")
                    nwbfile.electrodes.add_column(data=np.array(channel_locations[:,1], dtype=float), name="rel_y", description="y coordinate used for sorting")
                    nwbfile.electrodes.add_column(data=np.array(recording_si.get_property('group'), dtype=float), name="tetrode_id", description="Which of the four tetrodes the electrode belongs to")
                    nwbfile.electrodes.add_column(data=np.array(['MEC']*16, dtype=str), name="brain_region", description="Targeted brain region")


                except Exception as e:
                    print(e)

            #########
            # UNITS #
            #########

            import pandas as pd
            import spikeinterface.full as si

            local_path = f'/home/nolanlab/Work/Yiming_Project/Junji/derivatives/M{mouse:02d}/D{day:02d}/{session_type}/mountainsort5A/sub-{mouse:02d}_day-{day:02d}_ses-{session_type}_srt-mountainsort5A_analyzer'
            sorting_analyzer = session.get_sorting_analyzer(units_path=local_path)
            sorting = sorting_analyzer.sorting
            properies_to_keep = {key: value for key, value in sorting._properties.items() if key not in ['original_cluster_id', 'KSLabel', 'ContamPct', 'KSLabel_repeat', 'Amplitude']}
            sorting._properties = properies_to_keep

            add_sorting_to_nwbfile(sorting, nwbfile)

            quality_metrics_extension = sorting_analyzer.get_extension('quality_metrics')
            if quality_metrics_extension is None:
                sa_mem = sorting_analyzer.save_as(format='memory')
                quality_metrics = si.compute_quality_metrics(sa_mem, skip_pc_metrics=True)
            else:
                quality_metrics = sorting_analyzer.get_extension('quality_metrics').get_data()
            template_metrics = sorting_analyzer.get_extension('template_metrics').get_data()
            probe_locations = sorting_analyzer.get_extension("unit_locations").get_data()

            probe_locations_df = pd.DataFrame()
            for coord, data in zip(["x", "y", "z"], probe_locations.T, strict=True):
                probe_locations_df[f"coord_est_{coord}"] = data
            probe_locations_df["extremum_channel"] = si.get_template_extremum_channel(
                sorting_analyzer
            )

            all_unit_metadata = pd.concat([probe_locations_df, quality_metrics, template_metrics], axis=1)

            for column_name, unit_data in all_unit_metadata.items():
                if pd.api.types.is_integer_dtype(unit_data):
                    quality_metric_type = int
                else:
                    quality_metric_type = float
                
                nwbfile.units.add_column(name=column_name, data=unit_data.to_numpy(na_value=-1, dtype=quality_metric_type), description=f"{column_name}, computed using spikeinterface v0.104.0")

            #########
            # BEH   #
            #########

            behavior_module = nwbfile.create_processing_module(name="behavior", description="Processed behavioral data")

            if session_type == 'openfield':

                position_data = nap.load_file(f'/home/nolanlab/Work/Yiming_Project/Junji/derivatives/M{mouse:02d}/D{day:02d}/openfield/sub-M{mouse:02d}_ses-D{day:02d}of_synced_of_position.npz')

                timestamps = position_data.times()

                behavior_module.add(
                    pynwb.TimeSeries(
                        name='P_x',
                        data=position_data['P_x'].values,
                        unit='cm',
                        timestamps=timestamps,
                        description="x position of mouse in openfield arena",
                    )
                )

                behavior_module.add(
                    pynwb.TimeSeries(
                        name='P_y',
                        data=position_data['P_y'].values,
                        unit='cm',
                        timestamps=timestamps,
                        description="y position of mouse in openfield arena",
                    )
                )

                if 'head_direction' in position_data.columns:
                    behavior_module.add(
                        pynwb.TimeSeries(
                            name='head_direction',
                            data=position_data['head_direction'].values,
                            unit='degree',
                            timestamps=timestamps,
                            description="head direction of mouse in degrees.",
                        )
                    )
                else:
                    print(f"{mouse} {day} NO HEAD DIRECTION!!")


            elif session_type == 'vr':

                trial_type_mapping = {0: 'b', 1: 'nb', 2: 'probe'}

                task_type = session.get_task_type()

                processed_position = session.get_processed_position()

                if 'reward_loc' not in processed_position:

                    if ('dual' not in task_type) and ('300' not in task_type):
                        track_length = 200
                        reward_zone = 100

                    elif '300' in task_type:
                        track_length = 300
                        if 'r10' in task_type and ('r15' not in task_type):
                            reward_zone = 100
                        elif 'r15' in task_type and ('r10' not in task_type):
                            reward_zone = 150
                    
                    processed_position['track_length'] = track_length
                    processed_position['reward_loc'] = reward_zone

                raw_position = session.get_raw_position()

                processed_position['trial_type'] = processed_position['trial_type'].map(trial_type_mapping)

                all_trials = np.unique(raw_position['trial_number'])
                

                start_times = []
                end_times = []
                last_trial = False
                for trial_num in all_trials:
                    cuts = 250
                    trial_data = raw_position.query(f'trial_number == {trial_num}')

                    start_time = trial_data['time_seconds'].values[0]

                    end_of_trial_times = trial_data['time_seconds'].values[-cuts:]
                    track_length = processed_position.query(f'trial_number == {trial_num}')['track_length'].values[0]
                    if trial_num == all_trials[-1]:
                        last_trial = True

                    if not last_trial and np.max(trial_data['x_position_cm']) < 100:
                        # mouse did not actually do a trial
                        start_time = trial_data['time_seconds'].values[0]
                        end_time = end_of_trial_times[-1]
                    else:

                        if last_trial:
                            end_time = end_of_trial_times[-1]
                        else:
                            messy_end_track_stuff = end_of_trial_times[trial_data['x_position_cm'].values[-cuts:] > (track_length - 50)]
                            while len(messy_end_track_stuff) == 0:
                                cuts += 250
                                end_of_trial_times = trial_data['time_seconds'].values[-cuts:]
                                messy_end_track_stuff = end_of_trial_times[trial_data['x_position_cm'].values[-cuts:] > (track_length - 50)]
                            
                            end_time = messy_end_track_stuff[-1]
   

                    start_times.append(start_time)
                    end_times.append(end_time)

                trial_metadata = processed_position[['trial_number', 'trial_type', 'rewarded', 'track_length', 'reward_loc']]

                trials = nap.IntervalSet(
                    start=start_times,
                    end=end_times,
                    time_units='s',
                    metadata=trial_metadata,
                )

                behavior_module.add(
                    pynwb.TimeSeries(
                        name='P',
                        data=raw_position['x_position_cm'].values,
                        unit='cm',
                        timestamps=raw_position['time_seconds'].values,
                        description="x position of mouse along VR track",
                    )
                )
                behavior_module.add(
                    pynwb.TimeSeries(
                        name='S',
                        data=raw_position['speed_per200ms'].values,
                        unit='cm/s',
                        timestamps=raw_position['time_seconds'].values,
                        description="Speed along VR track in 200ms bins",
                    )
                )

                nwbfile.add_trial_column(name="trial_number", description="Index of trial during experiment")
                nwbfile.add_trial_column(name="rewarded", description="Whether the subject was rewarded during the trial")
                nwbfile.add_trial_column(name="track_length", description="Length of track in VR environment")
                nwbfile.add_trial_column(name="reward_loc", description="Location of reward zone along track")
                nwbfile.add_trial_column(name="trial_type", description="Type of trial. Either (b)eaconed, (n)on-(b)eaconed or (p)robe.")

                for trial in trials:
                    
                    start_time = trial['start'][0]
                    end_time = trial['end'][0]

                    trial_number = trial['trial_number'][0]
                    rewarded = trial['rewarded'][0]
                    track_length = trial['track_length'][0]
                    reward_loc = trial['reward_loc'][0]
                    trial_type = trial['trial_type'][0]

                    nwbfile.add_trial(
                        start_time=start_time,
                        stop_time=end_time,
                        trial_number=trial_number,
                        rewarded=rewarded,
                        track_length=track_length,
                        reward_loc=reward_loc,
                        trial_type=trial_type,
                    )
            
            configure_and_write_nwbfile(nwbfile=nwbfile, nwbfile_path=nwbfile_path)
