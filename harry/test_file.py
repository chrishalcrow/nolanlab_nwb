import pynapple as nap

mouse = 25
day = 16
session_type = 'OF1'

wolf_beh = nap.load_file(f'/run/user/1000/gvfs/smb-share:server=cmvm.datastore.ed.ac.uk,share=cmvm/sbms/groups/CDBS_SIDB_storage/NolanLab/ActiveProjects/Wolf/mecpy/data/clark2025/M{mouse}/D{day}/{session_type}/sub-M{mouse}_ses-D{day}_typ-{session_type}_beh.nwb')

chris_beh = nap.load_file(f'/home/nolanlab/fromgit/nolanlab_nwb/001854/sub-M{mouse}/sub-M{mouse}_ses-D{day}{session_type}_ecephys+behavior.nwb')
