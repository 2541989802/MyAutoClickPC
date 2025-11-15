import json
import os
from pathlib import Path
from azure_lane2.states.InLevel import InLevelState, InLevelStateImgPath
from azure_lane2.states.ShipRetire import ShipRetireState, ShipRetireStateImgPath
from azure_lane2.states.FilledHarb import FilledHarbState, FilledHarbStateImgPath
from states.image_state_info import StateVisualizer


def getExtraAzureLane():
    states = []
    states.append((FilledHarbState(), FilledHarbStateImgPath))
    states.append((ShipRetireState(), ShipRetireStateImgPath))
    states.append((InLevelState(), InLevelStateImgPath))
    visualizer = StateVisualizer()


    current_folder = os.path.dirname(os.path.abspath(__file__))
    visualization_folder = Path(os.path.join(current_folder, f"./visualization"))
    visualization_folder.mkdir(parents=True, exist_ok=True)
    for state, img_path in states:

        output_path = visualization_folder / f"{state.name}_visualization.jpg"


        temp_config_path = visualization_folder / f"temp_{state.name}.json"
        with open(temp_config_path, 'w', encoding='utf-8') as f:
            json.dump(state.config, f, indent=2, ensure_ascii=False)

        visualizer.visualize(
            image_path=img_path,
            config_path=str(temp_config_path),
            output_path=str(output_path),
            show=False
        )
        
        temp_config_path.unlink(missing_ok=True)
    return states