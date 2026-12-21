# Characters

Status: working choice, 2026-12-21.

## Base body
Made by script from the MakeHuman base mesh and its game skeleton, which are [released under CC0](https://raw.githubusercontent.com/makehumancommunity/mpfb2/master/LICENSE.md) (section C; none of the program code is used). 1.83 m tall, 14,478 triangles, 53 bones, at most 4 bones per point, metres, y up, facing +z. Head, eyes, hands, tunic, belt, trousers and boots are separate meshes on one skeleton.

Tested: loads in Godot 4.8 and holds a one-handed sword guard. Not tested: Unreal, moving animations, armour fit, first person. Missing: a female body, versions for distance, bare arms, hair, cloth details.

## Skeleton (version 1)
`root`, `pelvis`, `spine_01` to `spine_03`, `neck_01`, `head`, and with `_l` or `_r`: `clavicle`, `upperarm`, `lowerarm`, `hand`, `thigh`, `calf`, `foot`, `ball`, and three bones each for `thumb`, `index`, `middle`, `ring`, `pinky`.

The names follow Unreal's mannequin, which should help if we move. Bone directions may still differ. The skeleton is only for looks: the server decides hits with its own simple shapes in whole numbers. Weapons hang on `hand_r` with the origin at the guard and the blade along +y.

## Armour: one piece per part that can be hurt

| Body part | Bones | Light: leather and cloth | Middle: mail | Heavy: plate |
|---|---|---|---|---|
| Head | `neck_01`, `head` | padded cap | mail hood, kettle hat | closed helm |
| Chest | `spine_02`, `spine_03`, `clavicle` | padded jacket | mail shirt | breastplate |
| Stomach | `pelvis`, `spine_01` | wide belt | mail skirt | plate skirt |
| Left arm, right arm | `upperarm` to `hand` | bracer | mail sleeve | full arm plates |
| Left leg, right leg | `thigh` to `foot` | tall boots | mail leggings | full leg plates |

- Heavier protects more but is slower, louder and tiring. The gaps of plate (armpit, elbow, back of the knee, visor) stay visible, because aiming at them is a skill.
- Clothes under a piece are hidden, so nothing pokes through. Plate is fixed to single bones and never bends.
- The team tunic lies over the chest piece, so friend and enemy are clear.
- A hurt part shows: blood on the cloth, a limp, a hanging arm. Splints and bandages can be seen.
- Budget: 25,000 triangles with full armour close by, 3,000 far away. 40 people can be in one place (20 players, 20 visitors).

## Order of work
1. Idle, walk, run and guard in first and third person, agreed with the sword-fight test.
2. One full plate set and one leather set on this body.
3. The female body on the same skeleton, so all armour and movement is shared.
4. Faces, hair, versions for distance.
