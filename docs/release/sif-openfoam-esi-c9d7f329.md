# openfoam-esi.sif (c9d7f329): the container behind the hosted reproducibility check

This release carries the OpenFOAM container that every OpenFOAM number of
[aero-research-platform](https://github.com/ernesto01louis/aero-research-platform) is computed with. The
platform's hosted reproducibility check downloads it from here (`.github/workflows/hosted-repro.yml`,
ADR-050). It is not a release of the platform.

| | |
|---|---|
| File | `openfoam-esi.sif` (Apptainer/SIF, 455,575,368 bytes) |
| sha256 | `c9d7f32974c66bfbc924d407193bbf488fa165b2b35b01ee21ed9fdf9606e91c` |
| Recorded in | the platform's `containers/SHA256SUMS` |
| Built from | the platform's `containers/openfoam-esi.def`, attached here as `openfoam-esi.def` |
| Base image | `opencfd/openfoam-default:2412`, pinned as `sha256:1ba02114b1c025c370f2e269a07677c16c9bea8d990fcd75ac8378aff9d41b50` |

Check it before use:

    echo "c9d7f32974c66bfbc924d407193bbf488fa165b2b35b01ee21ed9fdf9606e91c  openfoam-esi.sif" | sha256sum --check

## Licence and source

The container holds OpenFOAM v2412 by OpenCFD Ltd, unmodified, under the GNU General Public License
version 3 or later, on top of the Linux packages of the upstream image, each under its own licence.
The definition file adds only empty directories and two locale variables.

The corresponding OpenFOAM source is published by OpenCFD:

- <https://dl.openfoam.com/source/v2412/OpenFOAM-v2412.tgz>
- <https://dl.openfoam.com/source/v2412/ThirdParty-v2412.tgz>

OPENFOAM is a registered trade mark of OpenCFD Ltd. This project is neither approved nor endorsed by
OpenCFD Ltd.
