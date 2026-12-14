# /preflight check — where to find each value, per engine

Read by `/preflight` (to draft the setup fields) and `/preflight check`. Parse inputs as text; never run the engine. When a value
is not where this table says, ask the researcher which file holds it rather than guessing.
Add a section here to support a new engine.

## Detecting the engine

| Signal | Engine |
|---|---|
| `*.mdp`, `*.top`/`*.itp`, `*.gro`, `gmx` / `gmx_mpi` in scripts | GROMACS |
| `*.in`/`*.mdin` with `&cntrl`, `*.prmtop`/`*.parm7`, `leap.in`/`tleap` input, `pmemd`/`sander` in scripts | Amber |
| Python driver importing `openmm` (or `simtk.openmm`), system `*.xml` | OpenMM |
| `plumed*.dat` or `PLUMED` in an engine command line | PLUMED (alongside an MD engine) |
| Python importing `pyscf` | PySCF |
| `*.inp` starting with `!` keywords and a `* xyz` block | ORCA |
| `*.com`/`*.gjf` with a `#` route line | Gaussian |
| `xtb` / `crest` command lines | xtb / CREST |
| `#SBATCH` lines | SLURM (any engine) |

## GROMACS

| Claim | Where | How |
|---|---|---|
| Temperature | `.mdp` `ref_t`, `tcoupl` | one value per tc-group; all should match the note |
| Pressure, ensemble | `.mdp` `pcoupl`, `ref_p` | `pcoupl = no` means NVT |
| Time step | `.mdp` `dt` (ps) | |
| Length | `.mdp` `nsteps` × `dt` | ps → ns/µs; for chained runs, sum the stages the note means |
| Replicas | `-multidir` / `-multi` directories, array size, `gen_seed` | count the run directories |
| Force field | `.top` `#include "<ff>.ff/forcefield.itp"` | |
| Water model | `.top` `#include "<ff>.ff/<water>.itp"`, solvent residue names | |
| Salt | `.top` `[ molecules ]` ion counts; box from last line of `.gro` | c(M) ≈ N_pairs / (0.6022 × V_nm³); subtract neutralising counter-ions before comparing |
| Constraints, cutoffs | `.mdp` `constraints`, `rcoulomb`, `rvdw`, `coulombtype` | only if the note mentions them |
| Speed (pilot) | `md.log` `Performance:` line | ns/day |

## Amber

| Claim | Where | How |
|---|---|---|
| Temperature | mdin `temp0`, `ntt` | `ntt = 0` means no thermostat |
| Pressure, ensemble | mdin `ntb`, `ntp`, `barostat`, `pres0` (bar) | `ntb = 1` constant volume, `ntb = 2` constant pressure |
| Time step | mdin `dt` (ps) | |
| Length | mdin `nstlim` × `dt` | sum over chained runs |
| Replicas | groupfile lines, `-ng`, run directories | |
| Force field, water | tleap input `source leaprc.…`, `loadAmberParams`, `solvateBox … <BOX>` | the prmtop alone does not name the force field |
| Salt | tleap `addIons`/`addIonsRand` counts and box | same concentration formula as GROMACS |
| Speed (pilot) | `mdout` `ns/day` | |

## OpenMM

| Claim | Where | How |
|---|---|---|
| Temperature, time step | driver `LangevinMiddleIntegrator(T, friction, dt)` or other integrator | read the units in the call |
| Pressure | `MonteCarloBarostat(P, T)` | absent means NVT |
| Length | `simulation.step(n)` × dt, or loops around it | |
| Force field, water | `ForceField('…xml', '…xml')` | |
| Salt | `Modeller.addSolvent(…, ionicStrength=…)` | |
| Speed (pilot) | `StateDataReporter` `speed=True` column | ns/day |

## PLUMED (with any MD engine)

| Claim | Where | How |
|---|---|---|
| Method | action keywords: `METAD`, `OPES_*`, `RESTRAINT`, `MOVINGRESTRAINT`, `ABMD`… | |
| Metadynamics | `METAD` `PACE`, `HEIGHT`, `SIGMA`, `BIASFACTOR`, `TEMP` | |
| Umbrella windows | number of window directories or `plumed.<i>.dat` files; `AT` and `KAPPA` | compare count and range with the note |
| Collective variables | the `ARG=` of the bias action and its definitions | |
| **Cross-check** | `METAD … TEMP` (or `kBT`) must equal the engine thermostat temperature | MISMATCH if not |

## QM codes

| Claim | PySCF | ORCA | Gaussian | xtb |
|---|---|---|---|---|
| Method / functional | `dft.RKS/UKS`, `mf.xc` | `!` line | route `#p` | `--gfn N` |
| Basis | `mol.basis` | `!` line | route | (n/a) |
| Charge, multiplicity | `mol.charge`, `mol.spin` (= 2S, not 2S+1) | `* xyz <charge> <mult>` | charge/mult line | `--chrg`, `--uhf` (unpaired electrons) |
| Solvent | `solvent` / `ddCOSMO` | `CPCM(…)` | `SCRF=` | `--alpb`/`--gbsa` |
| Task | `geomopt`, `Hessian` | `Opt`, `Freq` | `opt`, `freq` | `--opt`, `--hess` |
| Time (pilot) | script timing | `TOTAL RUN TIME` | `Elapsed time` | `wall-time` lines in the final timing block |

Watch the multiplicity conventions: PySCF `spin` and xtb `--uhf` count unpaired
electrons, ORCA and Gaussian use 2S+1. Convert before comparing.

## SLURM (any engine): cost cross-check

From `#SBATCH`: `--time`, `--gres=gpu:N` (or `--gpus`), `--ntasks` × `--cpus-per-task`,
`--array` size. The upper bound on cost is
`time × (GPUs or cores) × (number of jobs or array tasks)`. Compare it with the cost in
the note:

- Stated cost **above** the upper bound: MISMATCH (the requested time cannot deliver it).
- Upper bound far **above** the stated cost (more than ~3×): CHECK (over-requesting, or
  the stated cost is optimistic).
- If a pilot speed exists, extrapolate: `cost ≈ (planned length ÷ measured speed) ×
  resources × jobs` and compare within ~20%.

## Analysis campaigns

If the calculation is analysis only (no new simulation): check that the trajectories
named in the note exist on the stated machine (or hand that over to `/sim-paths`), and
that the script's stride, selections or parameters match the note where it states them.
Most claims here will be NOT CHECKED. Say so; that is fine.
