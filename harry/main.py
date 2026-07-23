from neuroconv.datainterfaces import OpenEphysRecordingInterface
from spikeinterface.extractors import read_openephys
import pynwb
from uuid import uuid4
from datetime import datetime, UTC
from zoneinfo import ZoneInfo
from pathlib import Path
import pandas as pd
from pynwb.file import Subject
from neuroconv.utils.dict import load_dict_from_file
from neuroconv.tools.spikeinterface import add_sorting_to_nwbfile
#import spatial_manifolds.data.preprocessing.behaviour as behavior_loading
import cv2
import numpy as np

from pynwb.device import Device
from pynwb.image import ImageSeries
from pynwb.epoch import TimeIntervals

#from mecpy_utils import compute_speed_miss_threshold, get_unit, get_trial_info
from argparse import ArgumentParser
active_projects_folder = Path('/run/user/1000/gvfs/smb-share:server=cmvm.datastore.ed.ac.uk,share=cmvm/sbms/groups/INCR-NolanLab/ActiveProjects/')


parser = ArgumentParser()

parser.add_argument("mouse", type=int)
parser.add_argument("day", type=int)
parser.add_argument("session")
parser.add_argument("--do_ephys", action='store_true', default=False)

parsed_args = parser.parse_args()

mouse = parsed_args.mouse
day = parsed_args.day
session_type = parsed_args.session
do_ephys = parsed_args.do_ephys

print(f"{do_ephys=}")

resources_folder = Path('/home/nolanlab/fromgit/nolanlab_nwb/harry/resources')
temp_folder = Path(f'/home/nolanlab/fromgit/nolanlab_nwb/harry/temp/sub-{mouse}_day-D{day}_typ-{session_type}')

def get_absolute_start_time(recording_path):

    sync_messages_path = list(
        recording_path.glob("*/*/sync_messages.txt")
    )
    sync_messages_path = sync_messages_path[0]
    with open(sync_messages_path) as f:
        sync_messages_string = f.read()
    millisec_time = int(sync_messages_string[62:75]) / 1000
    session_start_time = datetime.fromtimestamp(millisec_time, tz=ZoneInfo("GMT"))

    return session_start_time

def get_all_metadata_plus_probe_metadata(recording_interface, recording_si):
    all_metadata = recording_interface.get_metadata()
    probe_metadata = recording_si.get_annotation('probes_info')[0]
    all_metadata['Ecephys']['Device'][0]['name'] = 'DeviceEcephys'
    for key in ['description', 'manufacturer', 'model_name', 'serial_number']:
        all_metadata['Ecephys']['Device'][0][key] = probe_metadata[key]

    return all_metadata

if do_ephys:
    recording_path = temp_folder / 'Record Node 109'
    print(f"{recording_path=}")
else:
    harry_filepaths = pd.read_csv('/home/nolanlab/fromgit/nolanlab_nwb/harry/resources/harry_filepaths.csv')
    ephys_filepath = harry_filepaths.query(f'mouse == {mouse} & day == {day} & session == "{session_type}"')['filepath'].values[0]
    recording_path = active_projects_folder / ephys_filepath / 'Record Node 109'

print(recording_path)

analyzer_path = temp_folder / Path(f"sub-M{mouse}_ses-D{day}_typ-{session_type}_srt-kilosort4_analyzer.zarr")
if not analyzer_path.is_dir():
    analyzer_path =  temp_folder / f"sub-M{mouse}_ses-D{day}_typ-MCVR1_srt-kilosort4_analyzer.zarr"
    

#######################
# EXPERIMENT METADATA #
#######################

# Load metadata
metadata_path = resources_folder / "generic_metadata.yml"
metadata = load_dict_from_file(file_path=metadata_path)
metadata["NWBFile"]["session_description"] = (
    f"Mouse {mouse} on {day} of experiment. Session type is {session_type}."
)
metadata["NWBFile"]["identifier"] = str(uuid4())
metadata["NWBFile"]["session_start_time"] = get_absolute_start_time(recording_path)

# make initial nwbfile
nwbfile = pynwb.NWBFile(**metadata["NWBFile"])

# -----------------
# Add subject
# -------------------
 
mousedata_path = resources_folder / "mouse_data.csv"
mouse_data = pd.read_csv(mousedata_path).query(f'Mouse == "M{mouse}"')
subject = Subject(
    subject_id="M" + str(mouse),
    date_of_birth=datetime.strptime(mouse_data["DOB"].values[0], "%d-%b-%y")
    .replace(tzinfo=UTC)
    .astimezone(),
    description=mouse_data["Source"].values[0],
    weight=str(mouse_data["Weight - start"].values[0] / 1000) + " kg",
    sex=mouse_data["Gender"].values[0],
    species="Mus musculus",
)
nwbfile.subject = subject

# #############
# # RAW EPHYS #
# #############

# will need some spikeinterface info...
recording_si = read_openephys(recording_path)

# raw recording
recording_interface = OpenEphysRecordingInterface(recording_path, stream_name='Record Node 109#Neuropix-PXI-103.ProbeA', es_key="raw")
recording_interface.set_aligned_starting_time(-recording_si.get_start_time())
all_metadata = get_all_metadata_plus_probe_metadata(recording_interface, recording_si)
recording_interface.add_to_nwbfile(nwbfile, metadata=all_metadata)

# sync channel
sync_interface = OpenEphysRecordingInterface(recording_path, stream_name='Record Node 109#Neuropix-PXI-103.ProbeASYNC', es_key="sync")
sync_interface.set_aligned_starting_time(-recording_si.get_start_time())
sync_metadata = get_all_metadata_plus_probe_metadata(sync_interface, recording_si)
sync_interface.add_to_nwbfile(nwbfile, metadata=sync_metadata)

contact_ids = list(recording_si.get_probe().contact_ids)
contact_ids.append('ch_sync')
# add additional electrode info
nwbfile.electrodes.add_column(data=contact_ids, name="contact_id", description="Contact id on probe")

# Electrode brain locations 
all_contact_locations_path = resources_folder / "device_contact_id_annotations.csv"
all_contact_locations = pd.read_csv(all_contact_locations_path)
contact_locations = all_contact_locations.query(f'mouse == {mouse}')

anatomy_data = []
for contact_id in contact_ids[:384]:
    anatomy_data.append(contact_locations[contact_locations['device_contact_id'] == contact_id][['coord_CCFs_z', 'coord_CCFs_y', 'coord_CCFs_x', 'brain_region']].values[0])
anatomy_data.append(np.array([np.nan,np.nan,np.nan,'nan']))
anatomy_data = np.array(anatomy_data)


nwbfile.electrodes.add_column(data=np.array(anatomy_data[:,0], dtype=float), name="coord_CCFs_z", description="z coordinate in Common Coordinate Framework")
nwbfile.electrodes.add_column(data=np.array(anatomy_data[:,1], dtype=float), name="coord_CCFs_y", description="y coordinate in Common Coordinate Framework")
nwbfile.electrodes.add_column(data=np.array(anatomy_data[:,2], dtype=float), name="coord_CCFs_x", description="x coordinate in Common Coordinate Framework")
nwbfile.electrodes.add_column(data=np.array(anatomy_data[:,3], dtype=str), name="brain_region", description="Brain region according to Allen Atlas")


#########
# UNITS #
#########

import spikeinterface.full as si
sorting_analyzer = si.load_sorting_analyzer(analyzer_path)
bombcell_labels = si.bombcell_label_units(sorting_analyzer)
sorting_analyzer.set_sorting_property('bombcell_label', np.array(bombcell_labels['bombcell_label'].values).astype(str))

sorting = sorting_analyzer.sorting
properies_to_keep = {key: value for key, value in sorting._properties.items() if key not in ['original_cluster_id', 'KSLabel', 'ContamPct', 'KSLabel_repeat', 'Amplitude']}
sorting._properties = properies_to_keep

add_sorting_to_nwbfile(sorting, nwbfile)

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
    nwbfile.units.add_column(name=column_name, data=unit_data.to_numpy(), description=f"{column_name}, computed using spikeinterface v0.104.0")

# Unit brain locations
if mouse == 22 and day == 35:
    print('hello')
    clusters_filepath = resources_folder / "cluster_M22_D35.csv"
elif mouse == 22 and day == 40:
    clusters_filepath = resources_folder / "cluster_M22_D40.csv"
else:
    clusters_filepath = resources_folder / "all_cluster_brain_locations_chris.csv"
all_cluster_annotations = pd.read_csv(clusters_filepath)
cluster_annotations = all_cluster_annotations.query(f'mouse == {mouse} & day == {day}')


unit_coord_data = cluster_annotations[['coord_CCFs_z', 'coord_CCFs_y', 'coord_CCFs_x']].values
unit_region_data = np.array(cluster_annotations['brain_region'].values, dtype=str)

nwbfile.units.add_column(data=unit_coord_data[:,0], name="coord_CCFs_z", description="z coordinate in Common Coordinate Framework")
nwbfile.units.add_column(data=unit_coord_data[:,1], name="coord_CCFs_y", description="y coordinate in Common Coordinate Framework")
nwbfile.units.add_column(data=unit_coord_data[:,2], name="coord_CCFs_x", description="x coordinate in Common Coordinate Framework")
nwbfile.units.add_column(data=unit_region_data, name="brain_region", description="Brain region according to Allen Atlas")

#########
# VIDEO #
#########

video_path = Path(f"sub-M{mouse}_ses-D{day}{session_type}_video.avi")

video = cv2.VideoCapture(video_path)
num_frames = int(video.get(cv2.CAP_PROP_FRAME_COUNT))

if session_type in ['VR', 'MCVR']:
    bonsai_path = temp_folder / Path(f"M{mouse}_D{day}_side_capture.csv")
    all_sync_data = pd.read_csv(resources_folder / f'VR_dlc_sync_information.csv')
    time_column_name = 1
    bonsai_csv = pd.read_csv(bonsai_path, header=None)
elif session_type in ['OF1', 'OF2']:
    bonsai_path = temp_folder / Path(f"M{mouse}_D{day}_{session_type}.csv")
    all_sync_data = pd.read_csv(resources_folder / f'{session_type}_sync_information.csv')
    time_column_name = 0
    bonsai_csv = pd.read_csv(bonsai_path, header=None, sep=" ")

time_indexed_csv = bonsai_csv.set_index(pd.to_datetime(bonsai_csv[time_column_name])-pd.to_datetime(bonsai_csv[time_column_name])[0])
old_timestamps = np.array(time_indexed_csv.index.total_seconds())

dlc_intercept = all_sync_data.query(f'mouse == {mouse} & day == {day}')['intercept'].values[0]
dlc_slope = all_sync_data.query(f'mouse == {mouse} & day == {day}')['slope'].values[0]

dlc_synced_timestamps = dlc_slope*old_timestamps + dlc_intercept

if session_type in ['VR', 'MCVR']:

    vr_camera = Device(
        name = 'Blackfly BFS-U3-16S2M-CS with Sony IMX273 CMOS sensor and SV-0814H lens',
        description = 'Video taken at 30FPS with 1440x1080 resolution'
    )

    nwbfile.add_device(vr_camera)

    behavior_video = ImageSeries(
        name = 'side_capture',
        description = 'Side view of mouse, allowing for extraction of tongue position, pupil dilation and leg position.',
        dimension = [1440, 1080],
        timestamps = dlc_synced_timestamps,
        device = vr_camera,
        external_file = [video_path.name],
        format="external",
    )

    nwbfile.add_acquisition(behavior_video)

elif session_type in ['OF1', 'OF2']:

    of_camera = Device(
        name = 'Logitech B525',
        description = 'Video taken at 15FPS with 640 x 480 resolution'
    )

    nwbfile.add_device(of_camera)

    behavior_video = ImageSeries(
        name = 'top_capture',
        description = 'Top view of mouse, allowing for extraction of mouse position.',
        dimension = [640, 480],
        timestamps = dlc_synced_timestamps,
        device = of_camera,
        external_file = [video_path],
        format="external",
    )

    nwbfile.add_acquisition(behavior_video)

#############
# behavior #
#############

# usual experiment
#wolf_nwbfile = pynwb.read_nwb(f'/run/user/1000/gvfs/smb-share:server=cmvm.datastore.ed.ac.uk,share=cmvm/sbms/groups/CDBS_SIDB_storage/NolanLab/ActiveProjects/Wolf/mecpy/data/clark2025/M{mouse}/D{day}/{session_type}/sub-M{mouse}_ses-D{day}_typ-{session_type}_beh.nwb')

# mcvr
wolf_nwbfile = pynwb.read_nwb(f'/run/user/1000/gvfs/smb-share:server=cmvm.datastore.ed.ac.uk,share=cmvm/sbms/groups/INCR-NolanLab/ActiveProjects/Wolf/COHORT12/M{mouse}/D{day}/{session_type}/sub-{mouse}_day-{day}_ses-{session_type}_beh.nwb')

# import pynapple as nap

behavior_module = nwbfile.create_processing_module(name="behavior", description="Processed behavioral data")

# Add behavior
for behavior_type in wolf_nwbfile.acquisition.keys():
    # Add behavior
    behavior_data = wolf_nwbfile.acquisition[behavior_type]
    behavior_module.add(
        pynwb.TimeSeries(
            name=behavior_data.name,
            data=behavior_data.data[:],
            unit=behavior_data.unit,
            timestamps=behavior_data.timestamps[:],
            description=behavior_data.description,
        )
   )


if "VR" in session_type:
    nwbfile.add_trial_column(name="number", description="trial number")
    nwbfile.add_trial_column(name="type", description="trial type (b or nb)")
    nwbfile.add_trial_column(
        name="context", description="trial type (rz1 or rz2)"
    )
    nwbfile.add_trial_column(
        name="result",
        description="trial result (rewarded or unrewarded)",
    )
    nwbfile.add_trial_column(
        name="performance",
        description="trial performance (hit, miss, try, or slow)",
    )
    start_times = wolf_nwbfile.trials['start_time'][:]
    stop_times = wolf_nwbfile.trials['stop_time'][:]
    numbers = wolf_nwbfile.trials['number'][:]
    types = wolf_nwbfile.trials['type'][:]
    contexts = wolf_nwbfile.trials['context'][:]
    results = wolf_nwbfile.trials['result'][:]
    performances = wolf_nwbfile.trials['performance'][:]

    for start_time, stop_time, number, type, context, result, performance in zip(start_times, stop_times, numbers, types, contexts, results, performances):
        nwbfile.add_trial(
            start_time=start_time,
            stop_time=stop_time,
            number=number,
            type=type,
            context=context,
            result=result,
            performance=performance,
        )

import spikeinterface.full as si
si.set_global_job_kwargs(n_jobs=8)

from neuroconv.tools import configure_and_write_nwbfile
configure_and_write_nwbfile(nwbfile=nwbfile, nwbfile_path=temp_folder / f"sub-M{mouse}_ses-D{day}{session_type}_ecephys+behavior.nwb")
