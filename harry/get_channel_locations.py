from neuroconv.tools.spikeinterface.spikeinterface import _get_channel_name
import spikeinterface.full as si
import pandas as pd

# mouse 22, day 35

if False:
    
    recording = si.read_openephys('/home/nolanlab/fromgit/nolanlab_nwb/harry/temp/sub-22_day-D35_typ-OF1/Record Node 109')
    analyzer = si.load_sorting_analyzer('/home/nolanlab/fromgit/nolanlab_nwb/harry/temp/sub-22_day-D35_typ-OF1/sub-M22_ses-D35_typ-OF1_srt-kilosort4_analyzer.zarr')
    
    channel_ids = recording.channel_ids
    contact_ids = recording.get_probe().contact_ids
    
    channel_to_contact = dict(zip(channel_ids, contact_ids))
    
    extremum_channels = si.get_template_extremum_channel(analyzer).values()
    extremum_contact_ids = [channel_to_contact[extremum_channel] for extremum_channel in extremum_channels]
    
    locations_of_contact_ids = pd.read_csv('/home/nolanlab/fromgit/nolanlab_nwb/harry/resources/device_contact_id_annotations.csv')
    mouse_contact_ids = locations_of_contact_ids.query('mouse == 22')
    
    thedata = [mouse_contact_ids.query(f'device_contact_id == "{extremum_contact_id}"').values[0][1:] for extremum_contact_id in extremum_contact_ids]
    
    df = pd.DataFrame(thedata, columns=['device_contact_id','unit_location_x','unit_location_y','mouse','shank_id','Mouse','coord_SCs_z','coord_SCs_y','coord_SCs_x','coord_CCFs_z','coord_CCFs_y','coord_CCFs_x','brain_region'])
    df['day'] = 35


if True:
    
    recording = si.read_openephys('/home/nolanlab/fromgit/nolanlab_nwb/harry/temp/sub-22_day-D40_typ-OF1/Record Node 109')
    analyzer = si.load_sorting_analyzer('/home/nolanlab/fromgit/nolanlab_nwb/harry/temp/sub-22_day-D40_typ-OF1/sub-M22_ses-D40_typ-OF1_srt-kilosort4_analyzer.zarr')
    
    channel_ids = recording.channel_ids
    contact_ids = recording.get_probe().contact_ids
    
    channel_to_contact = dict(zip(channel_ids, contact_ids))
    
    extremum_channels = si.get_template_extremum_channel(analyzer).values()
    extremum_contact_ids = [channel_to_contact[extremum_channel] for extremum_channel in extremum_channels]
    
    locations_of_contact_ids = pd.read_csv('/home/nolanlab/fromgit/nolanlab_nwb/harry/resources/device_contact_id_annotations.csv')
    mouse_contact_ids = locations_of_contact_ids.query('mouse == 22')
    
    thedata = [mouse_contact_ids.query(f'device_contact_id == "{extremum_contact_id}"').values[0][1:] for extremum_contact_id in extremum_contact_ids]
    
    df = pd.DataFrame(thedata, columns=['device_contact_id','unit_location_x','unit_location_y','mouse','shank_id','Mouse','coord_SCs_z','coord_SCs_y','coord_SCs_x','coord_CCFs_z','coord_CCFs_y','coord_CCFs_x','brain_region'])
    df['day'] = 40
