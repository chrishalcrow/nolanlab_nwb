from neuroconv.datainterfaces import OpenEphysRecordingInterface
from pathlib import Path
import shutil
from pynwb.epoch import TimeIntervals
import pynwb
from uuid import uuid4
import pandas as pd
from pynwb.file import Subject
from neuroconv.utils.dict import load_dict_from_file
from neuroconv.tools.spikeinterface import add_sorting_to_nwbfile
import numpy as np
from loadi_nolanlab.Vandrey_2026 import Vandrey2026Experiment
from datetime import datetime, UTC

session_to_name = {
    1: {
        0: 'OF1',
        1: 'OBJ1',
        2: 'OF2',
    },
    2: {
        0: 'OF1',
        1: 'OBJOPTO1',
        2: 'OBJ1',
        3: 'OF2',
    },
    3: {
        0: 'OF1',
        1: 'OBJ1',
        2: 'OBJ2',
    },
    5: {
        0: 'OF1',
        1: 'OBJ1',
        2: 'OF2',
    },
    6: {
        0: 'OF1',
        1: 'OBJ1',
        2: 'OBJOPTO1',
        3: 'OBJ2',
        4: 'OF2',
    }
}

#clean_protocol = pd.read_csv(f'/home/nolanlab/fromgit/nolanlab_nwb/bri/resources/protocol_info/clean_protocol_{protocol}.csv')

do_ephys = True

resources_folder = Path('/home/nolanlab/fromgit/nolanlab_nwb/bri/resources')
active_projects_path = Path('/run/user/1000/gvfs/smb-share:server=cmvm.datastore.ed.ac.uk,share=cmvm/sbms/groups/INCR-NolanLab/ActiveProjects/')
experiment = Vandrey2026Experiment(active_projects_path)

mousedata_path = "/home/nolanlab/fromgit/nolanlab_nwb/bri/resources/mouse_data.csv"
all_mousedata = pd.read_csv(mousedata_path)


count = 0
#for mouse, dates in experiment.file_map.items():
for mouse, dates in {'D': {'2019-11-25': ['of']}}.items():

    for date, sessions in dates.items():

        mouse = str(mouse)

        mouse_data = all_mousedata.query(f'mouse_id == "{mouse}"')

        obj_counter = 1
        opto_counter = 1
        objopto_counter = 1
        of_counter = 1
        optobox_counter = 1

        for session_index, session_type in enumerate(sessions):

            session = experiment.get_session(mouse, date, session_type)

            protocol = int(session.path_dict['protocol'])

            session_to_name_protocol = session_to_name.get(protocol)
            if session_to_name_protocol is not None:
                session_name = session_to_name_protocol.get(session_index, '')
            else:
                session_name = ''

            if session_name != '':

                if 'OBJ' in session_name:
                    has_an_object = True
                    obj_counter += 1
                else:
                    has_an_object = False

                if 'OPTO' in session_name:
                    has_opto = True
                    opto_counter += 1
                else:
                    has_opto = False

                if 'OBJ' in session_name and 'OPTO' in session_name:
                    objopto_counter += 1

                if has_opto and has_an_object:
                    objopto_counter += 1

                if not has_opto and not has_an_object:
                    of_counter += 1

            else:
                has_an_object = session.has_object()
                has_opto = session.has_opto()
                has_position = session.has_position()

                if has_position:
                    if has_an_object and has_opto:
                        session_name = f'OBJOPTO{objopto_counter}'
                        objopto_counter += 1
                    if has_an_object and not has_opto:
                        session_name = f'OBJ{obj_counter}'
                        obj_counter += 1
                    if not has_an_object and has_opto:
                        session_name = f'OPTO{opto_counter}'
                        opto_counter += 1
                    if not has_an_object and not has_opto:
                        session_name = f'OF{of_counter}'
                        of_counter += 1
                        
                else:
                    if has_opto:
                        session_name = f'OPTOCAGE{optobox_counter}'
                        optobox_counter += 1

                    else:
                        raise ValueError(f'{mouse}, {date}, {session_type}')


            ephys_folder_name_split = Path(session.path_dict.get("ephys")).name.split('_')

            time_str = ephys_folder_name_split[1:3]
            try:
                start_time = datetime.strptime('_'.join(time_str), '%Y-%m-%d_%H-%M-%S').replace(tzinfo=UTC).astimezone()
            except:
                time_str = [time_str[0][:-1], time_str[1]]
                start_time = datetime.strptime('_'.join(time_str), '%Y-%m-%d_%H-%M-%S').replace(tzinfo=UTC).astimezone()

            stuff = 'behavior+ecephys'

            temp_folder = Path('/home/nolanlab/fromgit/nolanlab_nwb/bri/temp')
            mouse_folder = temp_folder / f"sub-{mouse}"
            mouse_folder.mkdir(exist_ok=True)
            nwbfile_path=mouse_folder / f"sub-{mouse}_ses-{date}-{time_str[1]}-protocol{protocol}-{session_name}_{stuff}.nwb"
            if nwbfile_path.is_file():
                continue

            if do_ephys:

                # 1. Define your source (datastore) and local destination paths
                # (Replace these with your actual network/local paths)
                source_dir = experiment.containing_folder /  session.path_dict['ephys']
                local_ephys = Path("/home/nolanlab/fromgit/nolanlab_nwb/bri/temp/temp_rec/") / Path(session.path_dict['ephys']).name

                # 2. Create the local folder if it doesn't exist
                
                if not local_ephys.is_dir():
                    local_ephys.mkdir()

                    # 4. Copy the "*_CH*" files
                    for file_path in source_dir.glob("*_CH*"):
                        shutil.copy(file_path, local_ephys / file_path.name)

                    settings_file = source_dir / "settings.xml"
                    shutil.copy(settings_file, local_ephys / settings_file.name)

            depth_path = Path(experiment.containing_folder /  session.path_dict['ephys']) / 'depth.txt'
            f = open(depth_path)
            depth = float(f.read())
            


            # Load metadata
            metadata_path = resources_folder / "generic_metadata.yml"
            metadata = load_dict_from_file(file_path=metadata_path)

            surgery_text = metadata['NWBFile']['surgery']
            surgery_text_with_depth = surgery_text.replace('DEPTH', str(depth))
            metadata['NWBFile']['surgery'] = surgery_text_with_depth

            metadata["NWBFile"]["session_description"] = (
                f"Mouse {mouse} on {date}. Session type is {session_type}."
            )
            metadata["NWBFile"]["identifier"] = str(uuid4())
            metadata["NWBFile"]["session_start_time"] = start_time

            # make initial nwbfile
            nwbfile = pynwb.NWBFile(**metadata["NWBFile"])


            mouse_description = "Sourced from MMRRC (RRID MMRRC_034614-UCD), bred in-house"
            mouse_genotype = "Heterozygous Cre positive"
            mouse_strain = "Tg(Sim1cre)KH21Gsat/Mmucd with C57BL/6J background"

            subject = Subject(
                subject_id= mouse_data['mouse_id'].values[0],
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
            # BEH   #
            #########

            behavior_module = nwbfile.create_processing_module(name="behavior", description="Processed behavioral data")

            if session.has_position():

                position_data = session.load_position()

                timestamps = position_data.times()

                behavior_module.add(
                    pynwb.TimeSeries(
                        name='P_x',
                        data=position_data['x'].values,
                        unit='cm',
                        timestamps=timestamps,
                        description="x position of mouse in openfield arena",
                    )
                )

                behavior_module.add(
                    pynwb.TimeSeries(
                        name='P_y',
                        data=position_data['y'].values,
                        unit='cm',
                        timestamps=timestamps,
                        description="y position of mouse in openfield arena",
                    )
                )

                behavior_module.add(
                    pynwb.TimeSeries(
                        name='head_direction',
                        data=position_data['head_direction'].values,
                        unit='degree',
                        timestamps=timestamps,
                        description="head direction of mouse in degrees.",
                    )
                )


            if has_an_object:

                object_positions = pd.read_csv('/home/nolanlab/fromgit/nolanlab_nwb/bri/resources/object_positions.csv')

                session_object_data = object_positions.query(f'mouse == {mouse} & date == "{date}" & session == "{session_type}"')
                if len(session_object_data) == 1:
                    
                    print(f"{session_object_data[['object_position_x', 'object_position_y']].values=}")
                    object_position_x, object_position_y = session_object_data[['object_position_x', 'object_position_y']].values[0]

                    behavior_module.add(
                        pynwb.TimeSeries(
                            name='obj_x',
                            data=object_position_x*np.ones(len(timestamps)),
                            unit='cm',
                            timestamps=timestamps,
                            description="x position of object in openfield arena",
                        )
                    )

                    behavior_module.add(
                        pynwb.TimeSeries(
                            name='obj_y',
                            data=object_position_y*np.ones(len(timestamps)),
                            unit='cm',
                            timestamps=timestamps,
                            description="y position of object in openfield arena",
                        )
                    )


            ########
            # OPTO #
            ########

            if has_opto:

                device_model = nwbfile.create_device_model(
                    name="PlexBright Compact LED module",
                    description="465nm fiber-coupled LED, 11.2mW output for channelrhodopsin activation",
                    manufacturer="PlexBright",
                    model_number="94021-150",
                )

                opto_device = nwbfile.create_device(
                    name="PlexBright Compact LED module",
                    model=device_model,
                )

                ogen_site = nwbfile.create_ogen_site(
                    name="OptogeneticStimulusSite",
                    device=opto_device,
                    description="Target of opto stimulation",
                    location="MEC",
                    excitation_lambda = 465.0
                )

                opto_pulses_df = session.load_opto()
                if opto_pulses_df is None:
                    continue

                if len(opto_pulses_df) > 0:
                    start_times = opto_pulses_df['opto_start_times']

                    opto_pulses = TimeIntervals(
                        name="opto",
                        description="Intervals during opto stimulation",
                    )

                    for _, row in opto_pulses_df.iterrows():

                        opto_pulses.add_row(
                            start_time=row['opto_start_times']/30_000,
                            stop_time=row['opto_end_times']/30_000,
                        )

                    _ = nwbfile.add_time_intervals(opto_pulses)
                else:
                    print('weird')


            #########
            # UNITS #
            #########

            if session.has_units():

                sorting = session.load_units(output="spikeinterface")
                properies_to_keep = {key: value for key, value in sorting._properties.items() if key not in ['original_cluster_id', 'KSLabel', 'ContamPct', 'KSLabel_repeat', 'Amplitude']}
                sorting._properties = properies_to_keep

                add_sorting_to_nwbfile(sorting, nwbfile)

            #########
            # EPHYS #
            #########

            

            if do_ephys:

                try:
                    recording_path = local_ephys
                    recording_si = session.load_ephys(ephys_path=local_ephys)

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

            from neuroconv.tools import configure_and_write_nwbfile

            
            configure_and_write_nwbfile(nwbfile=nwbfile, nwbfile_path=nwbfile_path)

            count += 1
