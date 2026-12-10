import pandas as pd
import pathlib
import soundfile as sf

renaming = {'BmAnt-A': 'bma',
            'BmAnt-B': 'bmb',  
            'BmAnt-Z': 'bmz',  
            'BmAnt-D': 'bmd',
            'BmD': 'bmd', 
            'Bp20': 'bp20',
            'Bp20Hz': 'bp20',
            'Bp20': 'bp20',
            'Bp20Hz': 'bp20',
            'Bp20Plus': 'bp20plus', 
            'Fin20Hz': 'bp20',
            'Fin20Plus': 'bp20plus', 
            'FinDS': 'bpd',
            'BpDS': 'bpd', 
            'BpDwnswp': 'bpd',
            'BpDswp': 'bpd',
            'BpDownsweep': 'bpd', 
            'UnsureBlueOrFinDownsweep': 'fm'}

# start_datetime	end_datetime	duration


raven_renaming_columns = {'Low Freq (Hz)': 'low_frequency',
                          'High Freq (Hz)': 'high_frequency', 
                          'Begin File': 'filename', 
                          'Delta Time (s)': 'duration'}


def convert_raven_to_biodcase(raven_folder_path, output_path):
    station_name = raven_folder_path.name
    selections = None
    wav_files = list(raven_folder_path.joinpath('wav').glob('*.wav'))
    if len(wav_files) > 0: 
        fs = sf.SoundFile(wav_files[0]).samplerate
    else: 
        fs = float(input('fs missing, please fill in'))
    for txt_path in raven_folder_path.glob('*.txt'): 
        if (station_name in txt_path.name) and ('.selections' in txt_path.name): 
            call_key = txt_path.name.split('.')[1]
            if call_key in renaming.keys(): 
                call_name = renaming[call_key]
                selections_call_type = pd.read_table(txt_path, parse_dates=['Begin Date Time'])
                selections_call_type['annotation'] = call_name
                if selections is None:
                    selections = selections_call_type
                else: 
                    selections = pd.concat([selections, selections_call_type], ignore_index=True)
                continue
    selections['dataset'] = station_name.lower()
    selections['annotator'] = 'unknown'
    selections_formatted = format_selections(selections, fs)
    selections_formatted.to_csv(output_path.joinpath(station_name.lower() + '.csv'), index=False)
    

def format_selections(selections, fs): 
    selections = selections.rename(columns=raven_renaming_columns)
    selections = selections.loc[selections.duration > 0]
    selections_filename_str = selections.filename.str.replace('.wav', '')

    if selections_filename_str.str[:4].isin(['200_', '201_']).all(): 
        filename_datetime = pd.to_datetime(selections_filename_str.str[4:], format='%Y-%m-%d_%H-%M-%S') 
    else: 
        if (selections_filename_str.str.len() > 15).all():
            selections_filename_str = selections_filename_str.str[:15]
        if (~selections_filename_str.str.contains('_')).all(): 
            filename_datetime = pd.to_datetime(selections_filename_str, format='%Y%m%d-%H%M%S') 
        else:
            filename_datetime = pd.to_datetime(selections_filename_str, format='%Y%m%d_%H%M%S') 
    selections.filename = filename_datetime.dt.strftime(date_format='%Y-%m-%dT%H-%M-%S_%f') + '.wav'
    selections.filename = selections.filename.str.replace('000000.wav', '000.wav')
    selections['start_datetime'] = filename_datetime + pd.to_timedelta(selections['Beg File Samp (samples)'] / fs, unit='seconds')
    selections['end_datetime'] = selections['start_datetime'] + pd.to_timedelta(selections.duration, unit='seconds')
    selections['start_datetime'] = selections['start_datetime'].apply(lambda x: x.isoformat(timespec='microseconds'))
    selections['end_datetime'] = selections['end_datetime'].apply(lambda x: x.isoformat(timespec='microseconds'))
    
    return selections[['dataset',
                       	'filename',
                        'annotation',
                        'annotator',
                        'low_frequency',
                        'high_frequency',
                        'start_datetime',
                        'end_datetime',
                        'duration'
                        ]]



if __name__ == "__main__": 
    folder_raven_tables = pathlib.Path(input('Where is the folder with the original Raven tables?'))
    # fs_str = input('What is the sampling frequency? Provide a number of a path to one file')
    # try: 
    #     fs = int(fs_str)
    # except: 
    #     fs = sf.SoundFile(fs_str).samplerate
    output_path = pathlib.Path(input('Where should we store the resulting csv file?'))
    for station_folder in folder_raven_tables.glob('*'): 
        if station_folder.is_dir():
            convert_raven_to_biodcase(station_folder, output_path)