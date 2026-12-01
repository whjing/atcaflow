This is only for the ATCA CABB L-band data set. 

当前软件包的配置模板及每个字段的填写方法见 [配置说明](docs/配置说明.md)，安装与命令见 [使用与内部逻辑](docs/使用与内部逻辑.md)，运行注意事项见 [运行防御说明](docs/运行防御说明.md)。
# File structure
## data_rpf
- Data downloaded from the atoa directly. which is the RPFITS format
## data_uv

# Work flow
## Loading data
load_split.py
可以通过传入c3246.json来读取信息，也可以通过命令行读取信息

test for ./data_rpf/2018-06-29_0156.C3246


### split
split 可以传入你想要的源，想要的时间
split后会对当天的所有观测成图

## calibration


# imaging
run_imagingDask.py

用dask分波段进行成图

# mask cube
make_cube.py
检查beam大小
先对每一个2d图片进行smooth
再拼接成3d的cube
-[ ] Add a function to cutout cube. 

# run rmsynthis
rm3d_pipe.py
运行rm synthesis
