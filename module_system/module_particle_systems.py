from header_particle_systems import *
#psf_always_emit         = 0x0000000002
#psf_global_emit_dir     = 0x0000000010
#psf_emit_at_water_level = 0x0000000020
#psf_billboard_2d        = 0x0000000100 # up_vec = dir, front rotated towards camera
#psf_billboard_3d        = 0x0000000200 # front_vec point to camera.
#psf_turn_to_velocity    = 0x0000000400
#psf_randomize_rotation  = 0x0000001000
#psf_randomize_size      = 0x0000002000
#psf_2d_turbulance       = 0x0000010000

####################################################################################################################
#   Each particle system contains the following fields:
#  
#  1) Particle system id (string): used for referencing particle systems in other files.
#     The prefix psys_ is automatically added before each particle system id.
#  2) Particle system flags (int). See header_particle_systems.py for a list of available flags
#  3) mesh-name.
####
#  4) Num particles per second:    Number of particles emitted per second.
#  5) Particle Life:    Each particle lives this long (in seconds).
#  6) Damping:          How much particle's speed is lost due to friction.
#  7) Gravity strength: Effect of gravity. (Negative values make the particles float upwards.)
#  8) Turbulance size:  Size of random turbulance (in meters)
#  9) Turbulance strength: How much a particle is affected by turbulance.
####
# 10,11) Alpha keys :    Each attribute is controlled by two keys and 
# 12,13) Red keys   :    each key has two fields: (time, magnitude)
# 14,15) Green keys :    For example scale key (0.3,0.6) means 
# 16,17) Blue keys  :    scale of each particle will be 0.6 at the
# 18,19) Scale keys :    time 0.3 (where time=0 means creation and time=1 means end of the particle)
#
# The magnitudes are interpolated in between the two keys and remain constant beyond the keys.
# Except the alpha always starts from 0 at time 0.
####
# 20) Emit Box Size :   The dimension of the box particles are emitted from.
# 21) Emit velocity :   Particles are initially shot with this velocity.
# 22) Emit dir randomness
# 23) Particle rotation speed: Particles start to rotate with this (angular) speed (degrees per second).
# 24) Particle rotation damping: How quickly particles stop their rotation
####################################################################################################################

particle_systems = [
  
    ("game_rain", psf_billboard_2d|psf_global_emit_dir|psf_always_emit, "prtcl_rain",
     500, 0.5, 0.33, 1.0, 10.0, 0.0,     #num_particles, life, damping, gravity_strength, turbulance_size, turbulance_strength
     (1.0, 0.3), (1, 0.3),        #alpha keys
     (1.0, 1.0), (1, 1.0),      #red keys
     (1.0, 1.0), (1, 1.0),      #green keys
     (1.0, 1.0), (1, 1.0),      #blue keys
     (1.0, 1.0),   (1.0, 1.0),   #scale keys
     (8.2, 8.2, 0.2),           #emit box size
     (0, 0, -10.0),               #emit velocity
     0.0,                       #emit dir randomness
     0,                       #rotation speed
     0.5                        #rotation damping
    ),
    ("game_snow", psf_billboard_3d|psf_global_emit_dir|psf_always_emit|psf_randomize_size|psf_randomize_rotation, "prt_mesh_snow_fall_1",
     150, 2, 0.2, 0.1, 30, 20,     #num_particles, life, damping, gravity_strength, turbulance_size, turbulance_strength
     (0.2, 1), (1, 1),        #alpha keys
     (1.0, 1.0), (1, 1.0),      #red keys
     (1.0, 1.0), (1, 1.0),      #green keys
     (1.0, 1.0), (1, 1.0),      #blue keys
     (1.0, 1.0),   (1.0, 1.0),   #scale keys
     (10, 10, 0.5),           #emit box size
     (0, 0, -5.0),               #emit velocity
     1,                       #emit dir randomness
     200,                       #rotation speed
     0.5                        #rotation damping
    ),
    
##    ("game_blood", psf_billboard_3d|psf_randomize_size|psf_randomize_rotation, "prtcl_dust_a",
##     50, 0.65, 0.95, 1.0, 10.0, 0.0,     #num_particles, life, damping, gravity_strength, turbulance_size, turbulance_strength
##     (0.3, 0.3), (1, 0.2),        #alpha keys
##     (1.0, 0.4), (1, 0.05),      #red keys
##     (1.0, 0.05),(1, 0.05),      #green keys
##     (1.0, 0.05),(1, 0.05),      #blue keys
##     (0.3, 0.5),   (1.0, 2.5),   #scale keys
##     (0.04, 0.01, 0.01),           #emit box size
##     (0, 1, 0.0),               #emit velocity
##     0.05,                       #emit dir randomness
##     0,                       #rotation speed
##     0.5                        #rotation damping
##    ),
##    
    ("game_blood", psf_billboard_3d |psf_randomize_size|psf_randomize_rotation,  "prt_mesh_blood_1",
     550, 0.72, 3.2, 0.55, 0, 0,        #FEOD blood patch tuned droplets
     (0.0, 0.80), (0.75, 0.65),          #alpha keys
     (0.1, 0.62), (1, 0.48),      #red keys (deep arterial crimson)
     (0.1, 0.08), (1, 0.05),       #green keys
     (0.1, 0.08), (1, 0.05),      #blue keys
     (0.0, 0.022),   (1, 0.030),  #scale keys
     (0, 0.06, 0),               #emit box size
     (0, 1.15, 0.35),                #emit velocity
     0.9,                       #emit dir randomness
     0,                         #rotation speed
     0,                         #rotation damping
    ),
    ("game_blood_2", psf_billboard_3d | psf_randomize_size|psf_randomize_rotation ,  "prt_mesh_blood_3",
     1600, 0.68, 3.0, 0.35, 0, 0,        #FEOD blood patch punchy mist (paired with FEOD prt_text_blood_3.dds)
     (0.0, 0.36), (0.75, 0.14),        #alpha keys
     (0.1, 0.68), (1, 0.50),      #red keys
     (0.1, 0.08), (1, 0.05),       #green keys
     (0.1, 0.08), (1, 0.05),      #blue keys
     (0.0, 0.18),   (1, 0.42),    #scale keys
     (0.01, 0.22, 0.01),             #emit box size
     (0.22, 0.36, 0.05),                 #emit velocity
     0.35,                         #emit dir randomness
     160,                       #rotation speed
     0,                       #rotation damping
     ),
    
 #   ("game_hoof_dust", psf_billboard_3d|psf_randomize_size|psf_randomize_rotation, "prtcl_dust_a",
 #    50, 1.0, 0.95, -0.1, 10.0, 0.0,     #num_particles, life, damping, gravity_strength, turbulance_size, turbulance_strength
 #    (0.0, 0.5), (1, 0.0),        #alpha keys
 #    (1.0, 0.9), (1, 0.05),      #red keys
 #    (1.0, 0.8),(1, 0.05),      #green keys
 #    (1.0, 0.7),(1, 0.05),      #blue keys
 #    (0.0, 7.5),   (1.0, 15.5),   #scale keys
 #    (0.2, 0.3, 0.2),           #emit box size
 #    (0, 0, 2.5),               #emit velocity
 #    0.05,                       #emit dir randomness
 #    100,                       #rotation speed
 #    0.5                        #rotation damping
 #   ),
     ("game_hoof_dust", psf_billboard_3d|psf_randomize_size|psf_randomize_rotation|psf_2d_turbulance, "prt_mesh_dust_1",#prt_mesh_dust_1
     5, 2.0,  10, 0.05, 10.0, 39.0, #num_particles, life, damping, gravity_strength, turbulance_size, turbulance_strength
     (0.2, 0.5), (1, 0.0),        #alpha keys
     (0, 1), (1, 1),        #red keys
     (0, 0.9),(1, 0.9),         #green keys
     (0, 0.78),(1, 0.78),         #blue keys
     (0.0, 2.0),   (1.0, 3.5),   #scale keys
     (0.2, 0.3, 0.2),           #emit box size
     (0, 0, 3.9),                 #emit velocity
     0.5,                         #emit dir randomness
     130,                       #rotation speed
     0.5                        #rotation damping
    ),

    ("game_hoof_dust_snow", psf_billboard_3d|psf_randomize_size, "prt_mesh_snow_dust_1",#prt_mesh_dust_1
     6, 2, 3.5, 1, 10.0, 0.0, #num_particles, life, damping, gravity_strength, turbulance_size, turbulance_strength
     (0.2, 1), (1, 1),        #alpha keys
     (0, 1), (1, 1),        #red keys
     (0, 1),(1, 1),         #green keys
     (0, 1),(1, 1),         #blue keys
     (0.5, 4),   (1.0, 5.7),   #scale keys
     (0.2, 1, 0.1),           #emit box size
     (0, 0, 1),                 #emit velocity
     2,                         #emit dir randomness
     0,                       #rotation speed
     0                        #rotation damping
    ),
     ("game_hoof_dust_mud", psf_billboard_2d|psf_randomize_size|psf_randomize_rotation|psf_2d_turbulance, "prt_mesh_mud_1",#prt_mesh_dust_1
     5, .7,  10, 3, 0, 0, #num_particles, life, damping, gravity_strength, turbulance_size, turbulance_strength
     (0, 1), (1, 1),        #alpha keys
     (0, .7), (1, .7),        #red keys
     (0, 0.6),(1, 0.6),         #green keys
     (0, 0.4),(1, 0.4),         #blue keys
     (0.0, 0.2),   (1.0, 0.22),   #scale keys
     (0.15, 0.5, 0.1),           #emit box size
     (0, 0, 15),                 #emit velocity
     6,                         #emit dir randomness
     200,                       #rotation speed
     0.5                        #rotation damping
    ),

    ("game_water_splash_1", psf_billboard_3d|psf_randomize_size|psf_randomize_rotation|psf_emit_at_water_level, "prtcl_drop",
     20, 0.85, 0.25, 0.9, 10.0, 0.0,     #num_particles, life, damping, gravity_strength, turbulance_size, turbulance_strength
     (0.3, 0.5), (1, 0.0),        #alpha keys
     (1.0, 1.0), (1, 1.0),      #red keys
     (1.0, 1.0), (1, 1.0),      #green keys
     (1.0, 1.0), (1, 1.0),      #blue keys
     (0.0, 0.3),   (1.0, 0.18),   #scale keys
     (0.3, 0.2, 0.1),           #emit box size
     (0, 1.2, 2.3),               #emit velocity
     0.3,                       #emit dir randomness
     50,                       #rotation speed
     0.5                        #rotation damping
    ),
    
    ("game_water_splash_2", psf_billboard_3d|psf_randomize_size|psf_randomize_rotation|psf_emit_at_water_level, "prtcl_splash_b",
     30, 0.4, 0.7, 0.5, 10.0, 0.0,     #num_particles, life, damping, gravity_strength, turbulance_size, turbulance_strength
     (0.3, 1.0), (1, 0.3),        #alpha keys
     (1.0, 1.0), (1, 1.0),      #red keys
     (1.0, 1.0), (1, 1.0),      #green keys
     (1.0, 1.0), (1, 1.0),      #blue keys
     (0.0, 0.25),   (1.0, 0.7),   #scale keys
     (0.4, 0.3, 0.1),           #emit box size
     (0, 1.3, 1.1),               #emit velocity
     0.1,                       #emit dir randomness
     50,                       #rotation speed
     0.5                        #rotation damping
    ),

    ("game_water_splash_3", psf_emit_at_water_level , "prt_mesh_water_wave_1",
     5, 2.0, 0, 0.0, 10.0, 0.0,     #num_particles, life, damping, gravity_strength, turbulance_size, turbulance_strength
     (0.03, 0.2), (1, 0.0),        #alpha keys
     (1.0, 1.0), (1, 1.0),      #red keys
     (1.0, 1.0), (1, 1.0),      #green keys
     (1.0, 1.0), (1, 1.0),      #blue keys
     (0.0, 3),   (1.0, 10),   #scale keys
     (0.0, 0.0, 0.0),           #emit box size
     (0, 0, 0),                 #emit velocity
     0.0,                       #emit dir randomness
     0,                       #rotation speed
     0.5                        #rotation damping
    ),

    ("torch_fire", psf_billboard_3d|psf_global_emit_dir|psf_always_emit|psf_randomize_size|psf_randomize_rotation, "prt_mesh_fire_1",
     50, 0.35, 0.2, 0.03, 10.0, 0.0,     #num_particles, life, damping, gravity_strength, turbulance_size, turbulance_strength
     (0.5, 0.8), (1, 0),        #alpha keys
     (0.5, 1.0), (1, 0.9),      #red keys
     (0.5, 0.7),(1, 0.3),       #green keys
     (0.5, 0.2), (1, 0.0),      #blue keys
     (0, 0.15),   (0.4, 0.3),   #scale keys
     (0.04, 0.04, 0.01),      #emit box size
     (0, 0, 0.5),               #emit velocity
     0.0,                       #emit dir randomness
     200,                       #rotation speed
     0.5                        #rotation damping
    ),
    ("fire_glow_1", psf_billboard_3d|psf_global_emit_dir|psf_always_emit, "prt_mesh_fire_2",
     2, 0.55, 0.2, 0.0, 10.0, 0.0,     #num_particles, life, damping, gravity_strength, turbulance_size, turbulance_strength
     (0.5, 0.9), (1, 0),          #alpha keys
     (0.0, 0.9), (1, 0.9),      #red keys
     (0.0, 0.7),(1, 0.7),       #green keys
     (0.0, 0.4), (1, 0.4),      #blue keys
     (0, 2),   (1.0, 2),        #scale keys
     (0.0, 0.0, 0.0),           #emit box size
     (0, 0, 0),                 #emit velocity
     0.0,                       #emit dir randomness
     0,
     0
    ),

    ("fire_glow_fixed", psf_billboard_3d|psf_global_emit_dir, "prt_mesh_fire_2",
     4, 100.0, 0.2, 0.0, 10.0, 0.0,     #num_particles, life, damping, gravity_strength, turbulance_size, turbulance_strength
     (-0.01, 1.0), (1, 1.0),          #alpha keys
     (0.0, 0.9), (1, 0.9),      #red keys
     (0.0, 0.7),(1, 0.7),       #green keys
     (0.0, 0.4), (1, 0.4),      #blue keys
     (0, 2),   (1.0, 2),        #scale keys
     (0.0, 0.0, 0.0),           #emit box size
     (0, 0, 0),                 #emit velocity
     0.0,                       #emit dir randomness
     0,
     0
    ),

    ("torch_smoke", psf_billboard_3d|psf_global_emit_dir|psf_always_emit, "prtcl_dust_a",
     15, 0.5, 0.2, -0.2, 10.0, 0.1,     #num_particles, life, damping, gravity_strength, turbulance_size, turbulance_strength
     (0.5, 0.25), (1, 0),       #alpha keys
     (0.0, 0.2), (1, 0.1),      #red keys
     (0.0, 0.2),(1, 0.09),      #green keys
     (0.0, 0.2), (1, 0.08),     #blue keys
     (0, 0.5),   (0.8, 2.5),    #scale keys
     (0.1, 0.1, 0.1),           #emit box size
     (0, 0, 1.5),               #emit velocity
     0.1                        #emit dir randomness
    ),
     ("flue_smoke_short", psf_billboard_3d|psf_global_emit_dir|psf_always_emit|psf_randomize_rotation|psf_randomize_size, "prtcl_dust_a",
     15, 1.5, 0.1, -0.0, 10.0, 12, #num_particles, life, damping, gravity_strength, turbulance_size, turbulance_strength
     (0.0, 0.3), (1, 0),        #alpha keys
     (0.0, 0.2), (1, 0.1),      #red keys
     (0.0, 0.2),(1, 0.09),      #green keys
     (0.0, 0.2), (1, 0.08),     #blue keys
     (0, 1.5),   (1, 7),          #scale keys
     (0, 0, 0),           #emit box size
     (0, 0, 1.5),               #emit velocity
     0.1,                        #emit dir randomness
     150,
     0.8,
    ),
    ("flue_smoke_tall", psf_billboard_3d|psf_global_emit_dir|psf_always_emit|psf_randomize_rotation|psf_randomize_size, "prtcl_dust_a",
     15, 3, 0.5, -0.0, 15.0, 12,#num_particles, life, damping, gravity_strength, turbulance_size, turbulance_strength
     (0, 0.35), (1, 0),         #alpha keys
     (0.0, 0.3), (1, 0.1),      #red keys
     (0.0, 0.3),(1, 0.1),       #green keys
     (0.0, 0.3), (1, 0.1),      #blue keys
     (0, 2),   (1, 7),        #scale keys
     (0, 0, 0),                 #emit box size
     (0, 0, 1.5),               #emit velocity
     0.1,                       #emit dir randomness
     150,
     0.5,
    ),

    ("war_smoke_tall", psf_billboard_3d|psf_global_emit_dir|psf_always_emit|psf_randomize_rotation|psf_randomize_size, "prt_mesh_smoke_1",
     5, 12, 0, 0, 7, 7, #num_particles, life, damping, gravity_strength, turbulance_size, turbulance_strength
     (0, 0.25), (1, 0),          #alpha keys
     (0.0, 1), (1, 0.8),      #red keys
     (0.0, 1),(1, 0.8),      #green keys
     (0.0, 1), (1, 0.8),     #blue keys
     (0, 2.2),   (1, 15),        #scale keys
     (0, 0, 0),                 #emit box size
     (0, 0, 2.2),               #emit velocity
     0.1,                        #emit dir randomness
     100,
     0.2,
    ),
    
     ("ladder_dust_6m", psf_billboard_3d, "prt_mesh_smoke_1",
     700, 0.9, 0, 0, 7, 7, #num_particles, life, damping, gravity_strength, turbulance_size, turbulance_strength
     (0, 0.25), (1, 0),          #alpha keys
     (0.0, 1), (1, 0.8),      #red keys
     (0.0, 1),(1, 0.8),      #green keys
     (0.0, 1), (1, 0.8),     #blue keys
     (0, 1),   (1, 2),        #scale keys
     (0.75, 0.75, 3.5),                 #emit box size  (6.5 is equal to (12m / 2) + 0.5)
     (0, 0, 0),               #emit velocity
     0.1,                        #emit dir randomness
     100,
     0.2,
    ),

     ("ladder_dust_8m", psf_billboard_3d, "prt_mesh_smoke_1",
     900, 0.9, 0, 0, 7, 7, #num_particles, life, damping, gravity_strength, turbulance_size, turbulance_strength
     (0, 0.25), (1, 0),          #alpha keys
     (0.0, 1), (1, 0.8),      #red keys
     (0.0, 1),(1, 0.8),      #green keys
     (0.0, 1), (1, 0.8),     #blue keys
     (0, 1),   (1, 2),        #scale keys
     (0.75, 0.75, 4.5),                 #emit box size  (6.5 is equal to (12m / 2) + 0.5)
     (0, 0, 0),               #emit velocity
     0.1,                        #emit dir randomness
     100,
     0.2,
    ),

     ("ladder_dust_10m", psf_billboard_3d, "prt_mesh_smoke_1",
     1100, 0.9, 0, 0, 7, 7, #num_particles, life, damping, gravity_strength, turbulance_size, turbulance_strength
     (0, 0.25), (1, 0),          #alpha keys
     (0.0, 1), (1, 0.8),      #red keys
     (0.0, 1),(1, 0.8),      #green keys
     (0.0, 1), (1, 0.8),     #blue keys
     (0, 1),   (1, 2),        #scale keys
     (0.75, 0.75, 5.5),                 #emit box size  (6.5 is equal to (12m / 2) + 0.5)
     (0, 0, 0),               #emit velocity
     0.1,                        #emit dir randomness
     100,
     0.2,
    ),

     ("ladder_dust_12m", psf_billboard_3d, "prt_mesh_smoke_1",
     1300, 0.9, 0, 0, 7, 7, #num_particles, life, damping, gravity_strength, turbulance_size, turbulance_strength
     (0, 0.25), (1, 0),          #alpha keys
     (0.0, 1), (1, 0.8),      #red keys
     (0.0, 1),(1, 0.8),      #green keys
     (0.0, 1), (1, 0.8),     #blue keys
     (0, 1),   (1, 2),        #scale keys
     (0.75, 0.75, 6.5),                 #emit box size  (6.5 is equal to (12m / 2) + 0.5)
     (0, 0, 0),               #emit velocity
     0.1,                        #emit dir randomness
     100,
     0.2,
    ),

     ("ladder_dust_14m", psf_billboard_3d, "prt_mesh_smoke_1",
     1500, 0.9, 0, 0, 7, 7, #num_particles, life, damping, gravity_strength, turbulance_size, turbulance_strength
     (0, 0.25), (1, 0),          #alpha keys
     (0.0, 1), (1, 0.8),      #red keys
     (0.0, 1),(1, 0.8),      #green keys
     (0.0, 1), (1, 0.8),     #blue keys
     (0, 1),   (1, 2),        #scale keys
     (0.75, 0.75, 7.5),                 #emit box size  (7.5 is equal to (14m / 2) + 0.5)
     (0, 0, 0),               #emit velocity
     0.1,                        #emit dir randomness
     100,
     0.2,
    ),

    ("ladder_straw_6m", psf_randomize_size | psf_randomize_rotation,  "prt_mesh_straw_1",
     700, 1, 2, 0.9, 10, 2,     #num_particles, life, damping, gravity_strength, turbulance_size, turbulance_strength
     (0.1, 1), (1, 1),          #alpha keys
     (0.1, 0.6), (1, 0.6),      #red keys
     (0.1, 0.5),(1, 0.5),       #green keys
     (0.1, 0.4), (1, 0.4),      #blue keys
     (0.0, 0.3),   (1, 0.3),    #scale keys
     (0.75, 0.75, 3.5),           #emit box size
     (0, 0, 0),                 #emit velocity
     2.3,                       #emit dir randomness
     200,                       #rotation speed
     0,                       #rotation damping
    ),

    ("ladder_straw_8m", psf_randomize_size | psf_randomize_rotation,  "prt_mesh_straw_1",
     900, 1, 2, 0.9, 10, 2,     #num_particles, life, damping, gravity_strength, turbulance_size, turbulance_strength
     (0.1, 1), (1, 1),          #alpha keys
     (0.1, 0.6), (1, 0.6),      #red keys
     (0.1, 0.5),(1, 0.5),       #green keys
     (0.1, 0.4), (1, 0.4),      #blue keys
     (0.0, 0.3),   (1, 0.3),    #scale keys
     (0.75, 0.75, 4.5),           #emit box size
     (0, 0, 0),                 #emit velocity
     2.3,                       #emit dir randomness
     200,                       #rotation speed
     0,                       #rotation damping
    ),

    ("ladder_straw_10m", psf_randomize_size | psf_randomize_rotation,  "prt_mesh_straw_1",
     1100, 1, 2, 0.9, 10, 2,     #num_particles, life, damping, gravity_strength, turbulance_size, turbulance_strength
     (0.1, 1), (1, 1),          #alpha keys
     (0.1, 0.6), (1, 0.6),      #red keys
     (0.1, 0.5),(1, 0.5),       #green keys
     (0.1, 0.4), (1, 0.4),      #blue keys
     (0.0, 0.3),   (1, 0.3),    #scale keys
     (0.75, 0.75, 5.5),           #emit box size
     (0, 0, 0),                 #emit velocity
     2.3,                       #emit dir randomness
     200,                       #rotation speed
     0,                       #rotation damping
    ),

    ("ladder_straw_12m", psf_randomize_size | psf_randomize_rotation,  "prt_mesh_straw_1",
     1300, 1, 2, 0.9, 10, 2,     #num_particles, life, damping, gravity_strength, turbulance_size, turbulance_strength
     (0.1, 1), (1, 1),          #alpha keys
     (0.1, 0.6), (1, 0.6),      #red keys
     (0.1, 0.5),(1, 0.5),       #green keys
     (0.1, 0.4), (1, 0.4),      #blue keys
     (0.0, 0.3),   (1, 0.3),    #scale keys
     (0.75, 0.75, 6.5),           #emit box size
     (0, 0, 0),                 #emit velocity
     2.3,                       #emit dir randomness
     200,                       #rotation speed
     0,                       #rotation damping
    ),

    ("ladder_straw_14m", psf_randomize_size | psf_randomize_rotation,  "prt_mesh_straw_1",
     1500, 1, 2, 0.9, 10, 2,     #num_particles, life, damping, gravity_strength, turbulance_size, turbulance_strength
     (0.1, 1), (1, 1),          #alpha keys
     (0.1, 0.6), (1, 0.6),      #red keys
     (0.1, 0.5),(1, 0.5),       #green keys
     (0.1, 0.4), (1, 0.4),      #blue keys
     (0.0, 0.3),   (1, 0.3),    #scale keys
     (0.75, 0.75, 7.5),           #emit box size
     (0, 0, 0),                 #emit velocity
     2.3,                       #emit dir randomness
     200,                       #rotation speed
     0,                       #rotation damping
    ),

    ("torch_fire_sparks", psf_billboard_3d|psf_global_emit_dir|psf_always_emit|psf_randomize_size,  "prt_sparks_mesh_1",
     10, 0.7, 0.2, 0, 10.0, 0.02,     #num_particles, life, damping, gravity_strength, turbulance_size, turbulance_strength
     (0.66, 1), (1, 0),          #alpha keys
     (0.1, 0.7), (1, 0.7),      #red keys
     (0.1, 0.5),(1, 0.5),       #green keys
     (0.1, 0.1), (1, 0.1),      #blue keys
     (0.1, 0.05),   (1, 0.05),  #scale keys
     (0.1, 0.1, 0.1),           #emit box size
     (0, 0, 0.9),               #emit velocity
     0.0,                       #emit dir randomness
     0,
     0,
    ),

    ("fire_sparks_1", psf_billboard_3d|psf_global_emit_dir|psf_always_emit|psf_randomize_size,  "prt_sparks_mesh_1",
     10, 1.5, 0.2, 0, 3, 10,     #num_particles, life, damping, gravity_strength, turbulance_size, turbulance_strength
     (0.6, 1), (1, 1),          #alpha keys
     (0.1, 0.7), (1, 0.7),      #red keys
     (0.1, 0.5),(1, 0.5),       #green keys
     (0.1, 0.1), (1, 0.1),      #blue keys
     (0.1, 0.07),   (1, 0.03),    #scale keys
     (0.17, 0.17, 0.01),           #emit box size
     (0, 0, 1),                 #emit velocity
     0.0,                       #emit dir randomness
     0,
     0,
    ),
    
    ("pistol_smoke", psf_billboard_3d, "prtcl_dust_a",
     90, 2.5, 0.6, -0.2, 60.0, 1.5,     #num_particles, life, damping, gravity_strength, turbulance_size, turbulance_strength
     (0.0, 0.75), (1, 0),       #alpha keys
     (0.0, 0.7), (1, 0.4),      #red keys
     (0.0, 0.7),(1, 0.4),       #green keys
     (0.0, 0.7), (1, 0.4),      #blue keys
     (0, 1.5),   (0.5, 11.0),   #scale keys
     (0.1, 0.1, 0.1),           #emit box size
     (2, 2, 0),                 #emit velocity
     0.1                        #emit dir randomness
    ),
    
#    ("cooking_fire", psf_billboard_3d|psf_global_emit_dir|psf_always_emit, "prtcl_fire",
#    50, 0.5, 0.2, -0.05, 30.0, 0.3,     #num_particles, life, damping, gravity_strength, turbulance_size, turbulance_strength
#    (0.5, 1), (1, 1),          #alpha keys
#     (0.5, 1.0), (1, 0.9),     #red keys
#     (0.5, 0.4), (1, 0.1),     #green keys
#     (0.5, 0.2), (1, 0.0),     #blue keys
#     (0.3, 0.9),   (0.9, 2),   #scale keys
#     (0.07, 0.07, 0.01),       #emit box size
#     (0, 0, 0.1),              #emit velocity
#     0.1                       #emit dir randomness
#    ),

     ("brazier_fire_1", psf_billboard_3d|psf_global_emit_dir|psf_always_emit|psf_randomize_size|psf_randomize_rotation, "prt_mesh_fire_1",
     25, 0.5, 0.1, 0.0, 10.0, 0.0,     #num_particles, life, damping, gravity_strength, turbulance_size, turbulance_strength
     (0.5, 0.4), (1.0, 0),        #alpha keys
     (0.5, 1.0), (1.0, 0.9),      #red keys
     (0.5, 0.7),(1.0, 0.3),       #green keys
     (0.5, 0.2), (1, 0.0),      #blue keys
     (0.1, 0.2),   (1.0, 0.5),      #scale keys
     (0.1, 0.1, 0.01),        #emit box size
     (0.0, 0.0, 0.4),                 #emit velocity
     0.0,                       #emit dir randomness
     100,                       #rotation speed
     0.2                        #rotation damping
     ),
#              ("cooking_smoke", psf_billboard_3d|psf_global_emit_dir|psf_always_emit|psf_randomize_rotation|psf_randomize_size, "prt_mesh_steam_1",
#     3, 3.5, 0.4, -0.03, 10.0, 10.9,     #num_particles, life, damping, gravity_strength, turbulance_size, turbulance_strength
#     (0.4, 1), (1, 0),          #alpha keys
 #    (0.0, 0.6), (1, 0.3),      #red keys
#     (0.0, 0.6),(1, 0.3),       #green keys
#     (0.0, 0.6), (1, 0.3),      #blue keys
#     (0, 2.5),   (0.9, 7.5),    #scale keys
 #    (0.1, 0.1, 0.06),          #emit box size
 #    (0, 0, 1.3),               #emit velocity
#     0.2,                       #emit dir randomness
 #    200,                       #rotation speed
 #    0.2,                       #rotation damping
 #   ),

    ("cooking_fire_1", psf_billboard_3d|psf_global_emit_dir|psf_always_emit|psf_randomize_size|psf_randomize_rotation, "prt_mesh_fire_1",
     25, 0.35, 0.1, 0.03, 10.0, 0.0,     #num_particles, life, damping, gravity_strength, turbulance_size, turbulance_strength
     (0.5, 0.8), (1, 0),        #alpha keys
     (0.5, 0.5*1.0), (1, 0.3*0.9),      #red keys
     (0.5, 0.5*0.7),(1, 0.3*0.3),       #green keys
     (0.5, 0.5*0.2), (1, 0.0),      #blue keys
     (0.1, 0.5),   (1, 1),      #scale keys
     (0.05, 0.05, 0.01),        #emit box size
     (0, 0, 1),                 #emit velocity
     0.0,                       #emit dir randomness
     200,                       #rotation speed
     0.0                        #rotation damping
     ),
    
    ("cooking_smoke", psf_billboard_3d|psf_global_emit_dir|psf_always_emit|psf_randomize_rotation|psf_randomize_size, "prt_mesh_smoke_1",
     4, 4, 0.1, 0, 3, 5, #num_particles, life, damping, gravity_strength, turbulance_size, turbulance_strength
     (0.2, 0.20), (1.0, 0.0),          #alpha keys
     (0.0, 0.8), (1.0, 1.0),      #red keys
     (0.0, 0.8),(1.0, 1.0),      #green keys
     (0.0, 0.85), (1.0, 1.0),     #blue keys
     (0.0, 0.65),   (1.0, 3.0),        #scale keys
     (0.0, 0.0, 0.0),           #emit box size
     (0.0, 0.0, 1.2),               #emit velocity
     0.0,                        #emit dir randomness
     0,
     0,
    ),

    ("food_steam", psf_billboard_3d|psf_global_emit_dir|psf_always_emit|psf_randomize_rotation|psf_randomize_size, "prt_mesh_steam_1",
     3, 1, 0, 0, 8.0, 1,     #num_particles, life, damping, gravity_strength, turbulance_size, turbulance_strength
     (0.5, 0.1), (1, 0),        #alpha keys
     (0.0, 1), (1, 0.1),        #red keys
     (0.0, 1),(1, 0.1),         #green keys
     (0.0, 1), (1, 0.1),        #blue keys
     (0, 0.2),   (0.9, 0.5),      #scale keys
     (0.05, 0.05, 0),          #emit box size
     (0, 0, 0.1),               #emit velocity
     0,                         #emit dir randomness
     100,                       #rotation speed
     0.5,                       #rotation damping
    ),

    ("candle_light", psf_billboard_3d|psf_global_emit_dir|psf_always_emit, "prt_mesh_candle_fire_1",
     7, 1.1, 0.6, -0.0, 10.0, 0.2,     #num_particles, life, damping, gravity_strength, turbulance_size, turbulance_strength
     (0.1, 0.5), (1, 0),        #alpha keys
     (0.5, 1.0), (1, 0.9),      #red keys
     (0.5, 0.6), (1, 0.1),      #green keys
     (0.5, 0.2), (1, 0.0),      #blue keys
     (0.3, 0.2),   (1, 0.0),    #scale keys
     (0.0, 0.0, 0.0),           #emit box size
     (0, 0, 0.09),              #emit velocity
      0,                        #emit dir randomness
      0,                        #rotation speed
      0                         #rotation damping
    ),
    ("candle_light_small", psf_billboard_3d|psf_global_emit_dir|psf_always_emit, "prt_mesh_candle_fire_1",
     4, 1.1, 0.6, -0.0, 10.0, 0.2,     #num_particles, life, damping, gravity_strength, turbulance_size, turbulance_strength
     (0.1, 0.8), (1, 0),        #alpha keys
     (0.5, 1.0), (1, 0.9),      #red keys
     (0.5, 0.6), (1, 0.1),      #green keys
     (0.5, 0.2), (1, 0.0),      #blue keys
     (0.3, 0.13),   (1, 0.0),   #scale keys
     (0.0, 0.0, 0.0),           #emit box size
     (0, 0, 0.06),              #emit velocity
      0,                        #emit dir randomness
      0,                        #rotation speed
      0                         #rotation damping
    ),
    ("lamp_fire", psf_billboard_3d|psf_global_emit_dir|psf_always_emit|psf_randomize_rotation|psf_randomize_size, "prt_mesh_fire_1",
     10, 0.8, 0.6, -0.0, 10.0, 0.4,     #num_particles, life, damping, gravity_strength, turbulance_size, turbulance_strength
     (0.1, 0.5), (1, 0),        #alpha keys
     (0.5, 1.0), (1, 0.9),      #red keys
     (0.5, 0.8), (1, 0.1),      #green keys
     (0.5, 0.4), (1, 0.0),      #blue keys
     (0.3, 0.35), (0.9, 0.5),    #scale keys
     (0.01, 0.01, 0.0),         #emit box size
     (0, 0, 0.35),               #emit velocity
     0.03,                      #emit dir randomness
     100,                       #rotation speed
     0.5,                       #rotation damping
    ),
#*-*-*-*-* D U M M Y *-*-*-*-#
    ("dummy_smoke", psf_billboard_3d|psf_randomize_size,  "prt_mesh_dust_1",
     500, 3, 15, -0.05, 10.0, 0.2,     #num_particles, life, damping, gravity_strength, turbulance_size, turbulance_strength
     (0.1, 0.5), (1, 0),        #alpha keys
     (0.1, 0.8), (1, 0.8),      #red keys
     (0.1, 0.7),(1, 0.7),       #green keys
     (0.1, 0.6), (1, 0.7),      #blue keys
     (0.0, 0.7),   (1, 2.2),    #scale keys
     (0.2, 0.2, 0.5),           #emit box size
     (0, 0, 0.05),               #emit velocity
     2,                         #emit dir randomness
     10,                        #rotation speed
     0.1,                       #rotation damping
    ),

    ("dummy_straw", psf_randomize_size | psf_randomize_rotation,  "prt_mesh_straw_1",
     500, 1, 2, 0.9, 10, 2,     #num_particles, life, damping, gravity_strength, turbulance_size, turbulance_strength
     (0.1, 1), (1, 1),          #alpha keys
     (0.1, 0.6), (1, 0.6),      #red keys
     (0.1, 0.5),(1, 0.5),       #green keys
     (0.1, 0.4), (1, 0.4),      #blue keys
     (0.0, 0.3),   (1, 0.3),    #scale keys
     (0.2, 0.2, 0.5),           #emit box size
     (0, 0, 0),                 #emit velocity
     2.3,                       #emit dir randomness
     200,                       #rotation speed
     0,                       #rotation damping
    ),

    ("dummy_smoke_big", psf_billboard_3d|psf_randomize_size,  "prt_mesh_dust_1",
     500, 9, 15, -0.05, 10.0, 0.2,     #num_particles, life, damping, gravity_strength, turbulance_size, turbulance_strength
     (0.1, 0.9), (1, 0),        #alpha keys
     (0.1, 0.8), (1, 0.8),      #red keys
     (0.1, 0.7),(1, 0.7),       #green keys
     (0.1, 0.6), (1, 0.7),      #blue keys
     (0.0, 5),   (1, 15.0),    #scale keys
     (3, 3, 5),           #emit box size
     (0, 0, 0.05),               #emit velocity
     2,                         #emit dir randomness
     10,                        #rotation speed
     0.1,                       #rotation damping
    ),

    ("dummy_straw_big", psf_randomize_size | psf_randomize_rotation,  "prt_mesh_straw_1",
     500, 3, 2, 2.0, 10, 2,     #num_particles, life, damping, gravity_strength, turbulance_size, turbulance_strength
     (0.1, 1), (1, 1),          #alpha keys
     (0.1, 0.6), (1, 0.6),      #red keys
     (0.1, 0.5),(1, 0.5),       #green keys
     (0.1, 0.4), (1, 0.4),      #blue keys
     (0.0, 0.8),   (1, 0.8),    #scale keys
     (3, 3, 3),           #emit box size
     (0, 0, 0),                 #emit velocity
     2.3,                       #emit dir randomness
     200,                       #rotation speed
     0,                       #rotation damping
    ),

#*-*-*-*-* D U M M Y  E N D *-*-*-*-#
#*-*-*-*-* GOURD *-*-*-*-#
    ("gourd_smoke", psf_billboard_3d|psf_randomize_size,  "prt_mesh_dust_1",
     500, 3, 15, -0.05, 10.0, 0.2,     #num_particles, life, damping, gravity_strength, turbulance_size, turbulance_strength
     (0.1, 0.5), (1, 0),        #alpha keys
     (0.1, 0.8), (1, 0.8),      #red keys
     (0.1, 0.7),(1, 0.7),       #green keys
     (0.1, 0.6), (1, 0.7),      #blue keys
     (0.0, 0.5),   (1, 1),    #scale keys
     (0.2, 0.2, 0.5),           #emit box size
     (0, 0, 0.05),               #emit velocity
     2,                         #emit dir randomness
     10,                        #rotation speed
     0.1,                       #rotation damping
    ),

    ("gourd_piece_1", psf_randomize_rotation,  "prt_gourd_piece_1",
     15, 1, 2, 0.9, 10, 2,     #num_particles, life, damping, gravity_strength, turbulance_size, turbulance_strength
     (0.1, 1), (1, 1),          #alpha keys
     (0.1, 0.6), (1, 0.6),      #red keys
     (0.1, 0.5),(1, 0.5),       #green keys
     (0.1, 0.4), (1, 0.4),      #blue keys
     (0.0, 1),   (1, 1),    #scale keys
     (0.2, 0.2, 0.5),           #emit box size
     (0, 0, 0),                 #emit velocity
     2.3,                       #emit dir randomness
     200,                       #rotation speed
     0,                       #rotation damping
    ),
    
    ("gourd_piece_2", psf_randomize_size | psf_randomize_rotation,  "prt_gourd_piece_2",
     50, 1, 2, 0.9, 10, 2,     #num_particles, life, damping, gravity_strength, turbulance_size, turbulance_strength
     (0.1, 1), (1, 1),          #alpha keys
     (0.1, 0.6), (1, 0.6),      #red keys
     (0.1, 0.5),(1, 0.5),       #green keys
     (0.1, 0.4), (1, 0.4),      #blue keys
     (0.0, 1),   (1, 1),    #scale keys
     (0.2, 0.2, 0.5),           #emit box size
     (0, 0, 0),                 #emit velocity
     2.3,                       #emit dir randomness
     200,                       #rotation speed
     0,                       #rotation damping
    ),

    
##    ("rat_particle", psf_global_emit_dir|psf_2d_turbulance | psf_randomize_size |psf_billboard_3d,  "rat_particle",
##     500, 4, 0, 0, 20, 10,      #num_particles, life, damping, gravity_strength, turbulance_size, turbulance_strength
##     (0.1, 1), (1, 1),          #alpha keys
##     (0.1, 0.6), (1, 0.6),      #red keys
##     (0.1, 0.5),(1, 0.5),       #green keys
##     (0.1, 0.4), (1, 0.4),      #blue keys
##     (0.1, 1),   (1, 1),        #scale keys
##     (0.1, 0.1, 0.1),           #emit box size
##     (0, 0, 0),                 #emit velocity
##     5,                         #emit dir randomness
##    ),

#*-*-*-**** BLOOD ****-*-*-*#
    
##("blood_hit_1", psf_billboard_3d | psf_randomize_size ,  "prt_mesh_blood_1",
##     5000, 0.5, 6, 0.5, 0, 0,        #num_particles, life, damping, gravity_strength, turbulance_size, turbulance_strength
##     (0.1, 1), (1, 0),          #alpha keys
##     (0.1, 0.6), (1, 0.6),      #red keys
##     (0.1, 0.5),(1, 0.5),       #green keys
##     (0.1, 0.4), (1, 0.4),      #blue keys
##     (0.0, 0.05),   (1, 0.05),  #scale keys
##     (0, 0.5, 0),               #emit box size
##     (0, -1, 0),                #emit velocity
##     1.5,                       #emit dir randomness
##     0,                         #rotation speed
##     0,                         #rotation damping
##    ),
##    #("blood_hit_2", 0 ,  "prt_mesh_blood_2",
##    # 500, 0.3, 0,0, 0, 0,       #num_particles, life, damping, gravity_strength, turbulance_size, turbulance_strength
##    # (0.1, 1), (1, 0.0),        #alpha keys
##    # (0.1, 0.6), (1, 0.6),      #red keys
##    # (0.1, 0.5),(1, 0.5),       #green keys
##    # (0.1, 0.4), (1, 0.4),      #blue keys
##    # (0.0, 0.4),   (1, 2),      #scale keys
##    # (0.0, 0.0, 0.0),           #emit box size
##    # (0, -0.1, 0),              #emit velocity
##    # 0,                         #emit dir randomness
##    # 0,                         #rotation speed
##    # 0,                         #rotation damping
##    # ),
##    ("blood_hit_3", psf_billboard_3d | psf_randomize_size ,  "prt_mesh_blood_3",
##     500, 0.3, 1,0.0, 0, 0,        #num_particles, life, damping, gravity_strength, turbulance_size, turbulance_strength
##     (0.1, 1), (1, 0.0),        #alpha keys
##     (0.1, 0.6), (1, 0.6),      #red keys
##     (0.1, 0.5),(1, 0.5),       #green keys
##     (0.1, 0.4), (1, 0.4),      #blue keys
##     (0.0, 0.2),   (1, 0.8),    #scale keys
##     (0.0, 0.3, 0.0),           #emit box size
##     (0, 1, 0),                 #emit velocity
##     1,                         #emit dir randomness
##     250,                       #rotation speed
##     0,                       #rotation damping
##     ),
    
#*-*-*-**** BLOOD  END ****-*-*-*#

#-*-*-*- Fire Fly Deneme *-*-*-*-#    
     ("fire_fly_1", psf_billboard_3d|psf_global_emit_dir|psf_always_emit, "prt_sparks_mesh_1",
     2, 5, 1.2, 0, 50, 7,     #num_particles, life, damping, gravity_strength, turbulance_size, turbulance_strength
     (0.1, 0.8), (1, 0.2),        #alpha keys
     (0.5, .7), (1, 0.7),      #red keys
     (0.5, 0.8), (1, 0.8),      #green keys
     (0.5, 1), (1, 1),      #blue keys
     (0, 0.1),   (1, 0.1),    #scale keys
     (20, 20, 0.5),             #emit box size
     (0, 0, 0),              #emit velocity
      5,                        #emit dir randomness
      0,                        #rotation speed
      0                         #rotation damping
       ),
     ("bug_fly_1", psf_billboard_2d | psf_always_emit, "prt_mesh_rose_a",
     20, 8, 0.02, 0.025, 1, 5,     #num_particles, life, damping, gravity_strength, turbulance_size, turbulance_strength
     (0, 1), (1, 1),        #alpha keys
     (0, 0.5), (1, 0.5),      #red keys
     (0, 0.5), (1, 0.5),      #green keys
     (0, 0.5), (1, 0.5),      #blue keys
     (0, 0.25),   (1, 0.25),    #scale keys
     (10, 5, 0.1),             #emit box size
     (0, 0, -0.9),              #emit velocity
      0.01,                        #emit dir randomness
      10,                        #rotation speed
      0,                         #rotation damping
    ),
#-*-*-*- Fire Fly End*-*-*-*-#
#-*-*-*- Moon Beam *-*-*-*-*-*-*#
    ("moon_beam_1", psf_billboard_2d|psf_global_emit_dir|psf_always_emit|psf_randomize_size, "prt_mesh_moon_beam",#prt_mesh_moon_beam
     2, 4, 1.2, 0, 0, 0,          #num_particles, life, damping, gravity_strength, turbulance_size, turbulance_strength
     (0.5, 1), (1, 0),            #alpha keys
     (0, 0.4), (1, 0.4),                #red keys
     (0, 0.5), (1, 0.5),                #green keys
     (0, 0.6), (1, 0.6),                #blue keys
     (0, 2),   (1, 2.2),        #scale keys
     (1, 1, 0.2),                 #emit box size
     (0, 0, -2),                     #emit velocity
      0,                            #emit dir randomness
      100,                          #rotation speed
      0.5,                          #rotation damping
       ),
     ("moon_beam_paricle_1", psf_billboard_3d|psf_global_emit_dir|psf_always_emit|psf_randomize_size, "prt_sparks_mesh_1",
     10, 1.5, 1.5, 0, 10, 10,            #num_particles, life, damping, gravity_strength, turbulance_size, turbulance_strength
     (0.5, 1), (1, 0.0),            #alpha keys
     (0.5, .5), (1, 0.5),           #red keys
     (0.5, 0.7), (1, 0.7),          #green keys
     (0.5, 1), (1, 1),              #blue keys
     (0, 0.1),   (1, 0.1),        #scale keys
     (1, 1, 4),                 #emit box size
     (0, 0, 0),                     #emit velocity
      0.5,                            #emit dir randomness
      0,                            #rotation speed
      0                             #rotation damping
       ),
#-*-*-*- Moon Beam End *-*-*-*-*-*-*#
#-*-*-*- Stone Smoke *-*-*-*-*-*-*#
##("stone_hit_1", psf_billboard_3d | psf_randomize_size | psf_randomize_rotation,  "prt_mesh_dust_1",
##     5000, 0.5, 6, 0.1, 0, 0,       #num_particles, life, damping, gravity_strength, turbulance_size, turbulance_strength
##     (0.1, .2), (1, 0),             #alpha keys
##     (0.5, 0.7), (1, 0.7),          #red keys
##     (0.5, 0.6), (1, 0.6),          #green keys
##     (0.5, 0.6), (1, 0.6),          #blue keys
##     (0.0, .2),   (1, 0.7),         #scale keys
##     (0, 0.3, 0),                   #emit box size
##     (0, 0, 0),                     #emit velocity
##     1.1,                           #emit dir randomness
##     200,                           #rotation speed
##     0.8,                           #rotation damping
##    ),
#-*-*-*- Stone Smoke END -*-*-*-*-*#
    ("night_smoke_1", psf_billboard_3d|psf_global_emit_dir|psf_always_emit, "prt_mesh_dust_1",
     5, 10, 1.5, 0, 50, 2,      #num_particles, life, damping, gravity_strength, turbulance_size, turbulance_strength
     (0.3, 0.1), (1, 0),        #alpha keys
     (0.5, 0.5), (1, 0.5),      #red keys
     (0.5, 0.5), (1, 0.5),      #green keys
     (0.5, 0.5), (1, 0.6),      #blue keys
     (0, 10),   (1, 10),        #scale keys
     (25, 25, 0.5),               #emit box size
     (0, 1, 0),                 #emit velocity
      2,                        #emit dir randomness
      20,                       #rotation speed
      1                         #rotation damping
       ),
#-*-*-*- Fire For Fireplace -*-*-*-#
    ("fireplace_fire_small", psf_billboard_3d|psf_global_emit_dir|psf_always_emit|psf_randomize_size|psf_randomize_rotation, "prt_mesh_fire_1",
     25, 0.8, 0.2, -0.1, 10.0, 0.0,     #num_particles, life, damping, gravity_strength, turbulance_size, turbulance_strength
     (0.5, 0.5), (1, 0),        #alpha keys
     (0.5, 1.0), (1, 0.9),      #red keys
     (0.5, 0.7),(1, 0.3),       #green keys
     (0.5, 0.2), (1, 0.0),      #blue keys
     (0, 0.2),   (1, 0.7),   #scale keys
     (0.2, 0.1, 0.01),      #emit box size
     (0, 0, 0.2),               #emit velocity
     0.1,                       #emit dir randomness
     100,                       #rotation speed
     0.5                        #rotation damping
    ),
    ("fireplace_fire_big", psf_billboard_3d|psf_global_emit_dir|psf_always_emit|psf_randomize_size|psf_randomize_rotation, "prt_mesh_fire_1",
     35, 0.6, 0.2, -0.2, 10.0, 0.0,     #num_particles, life, damping, gravity_strength, turbulance_size, turbulance_strength
     (0.5, 0.5), (1, 0),        #alpha keys
     (0.5, 1.0), (1, 0.9),      #red keys
     (0.5, 0.7),(1, 0.3),       #green keys
     (0.5, 0.2), (1, 0.0),      #blue keys
     (0, 0.4),   (1, 1),   #scale keys
     (0.4, 0.2, 0.01),            #emit box size
     (0, 0, 0.4),               #emit velocity
     0.1,                       #emit dir randomness
     100,                       #rotation speed
     0.5                        #rotation damping
    ),  
#-*-*-*- Fire For Fireplace -*-*-*-#
#-*-*-*- Village Fire *-*-*-*-#
    ("village_fire_big", psf_billboard_3d|psf_global_emit_dir|psf_always_emit|psf_randomize_size|psf_randomize_rotation, "prt_mesh_fire_1",
     50, 1.0, 0, -1.2, 25.0, 10.0,     #num_particles, life, damping, gravity_strength, turbulance_size, turbulance_strength
     (0.2, 0.7), (1, 0),        #alpha keys
     (0.2, 1.0), (1, 0.9),      #red keys
     (0.2, 0.7),(1, 0.3),       #green keys
     (0.2, 0.2), (1, 0.0),      #blue keys
     (0, 2),   (1, 6),          #scale keys
     (2.2, 2.2, 0.2),           #emit box size
     (0, 0, 0.0),               #emit velocity
     0.0,                       #emit dir randomness
     250,                       #rotation speed
     0.3                        #rotation damping
    ),
    ("village_fire_smoke_big", psf_billboard_3d|psf_global_emit_dir|psf_always_emit|psf_randomize_size|psf_randomize_rotation, "prt_mesh_smoke_1",
     30, 2, 0.3, -1, 50.0, 10.0,     #num_particles, life, damping, gravity_strength, turbulance_size, turbulance_strength
     (0.5, 0.15), (1, 0),        #alpha keys
     (0.2, 0.4), (1, 0.2),      #red keys
     (0.2, 0.4),(1, 0.2),       #green keys
     (0.2, 0.4), (1, 0.2),      #blue keys
     (0, 6),   (1, 8),          #scale keys
     (2, 2, 1),           #emit box size
     (0, 0, 5),               #emit velocity
     0.0,                       #emit dir randomness
     0,                       #rotation speed
     0.1                        #rotation damping
    ), 
    ("map_village_fire", psf_billboard_3d|psf_global_emit_dir|psf_always_emit|psf_randomize_size|psf_randomize_rotation, "prt_mesh_fire_1",
     20, 1.0, 0, -0.2, 3.0, 3.0,     #num_particles, life, damping, gravity_strength, turbulance_size, turbulance_strength
     (0.2, 0.7), (1, 0),        #alpha keys
     (0.2, 1.0), (1, 0.9),      #red keys
     (0.2, 0.7),(1, 0.3),       #green keys
     (0.2, 0.2), (1, 0.0),      #blue keys
     (0, 0.15),   (1, 0.45),    #scale keys
     (0.2, 0.2, 0.02),           #emit box size
     (0, 0, 0.0),               #emit velocity
     0.0,                       #emit dir randomness
     250,                       #rotation speed
     0.3                        #rotation damping
    ),
    ("map_village_fire_smoke", psf_billboard_3d|psf_global_emit_dir|psf_always_emit|psf_randomize_size|psf_randomize_rotation, "prt_mesh_smoke_1",
     25, 2.5, 0.3, -0.15, 3.0, 3.0,     #num_particles, life, damping, gravity_strength, turbulance_size, turbulance_strength
     (0.5, 0.15), (1, 0),       #alpha keys
     (0.2, 0.4), (1, 0.3),      #red keys
     (0.2, 0.4),(1, 0.3),       #green keys
     (0.2, 0.4), (1, 0.3),      #blue keys
     (0, 0.6),   (1, 0.9),      #scale keys
     (0.2, 0.2, 0.1),           #emit box size
     (0, 0, 0.03),              #emit velocity
     0.0,                       #emit dir randomness
     0,                         #rotation speed
     0.1                        #rotation damping
    ), 
    ("map_village_looted_smoke", psf_billboard_3d|psf_global_emit_dir|psf_always_emit|psf_randomize_size|psf_randomize_rotation, "prt_mesh_smoke_1",
     20, 3, 0.3, -0.11, 3.0, 2.0,     #num_particles, life, damping, gravity_strength, turbulance_size, turbulance_strength
     (0.5, 0.15), (1, 0),       #alpha keys
     (0.2, 0.5), (1, 0.5),      #red keys
     (0.2, 0.5),(1, 0.5),       #green keys
     (0.2, 0.5), (1, 0.5),      #blue keys
     (0, 0.7),   (1, 1.3),      #scale keys
     (0.2, 0.2, 0.1),           #emit box size
     (0, 0, 0.015),             #emit velocity
     0.0,                       #emit dir randomness
     0,                         #rotation speed
     0.1                        #rotation damping
    ), 
##### Dungeon Water Drops #####
    ("dungeon_water_drops", psf_billboard_2d|psf_global_emit_dir|psf_always_emit, "prtcl_rain",
     1, 1, 0.33, 0.8, 0, 0, #num_particles, life, damping, gravity_strength, turbulance_size, turbulance_strength
     (1.0, 0.2), (1, 0.2),      #alpha keys
     (1.0, 1.0), (1, 1.0),      #red keys
     (1.0, 1.0), (1, 1.0),      #green keys
     (1.0, 1.0), (1, 1.0),      #blue keys
     (1.0, 0.8),   (1.0, 0.8),  #scale keys
     (0.05, 0.05, 0.5),         #emit box size
     (0, 0, -5.0),              #emit velocity
     0.0,                       #emit dir randomness
     0,                         #rotation speed
     0,                         #rotation damping
     ), 
##### Dungeon Water Drops  END #####
    ("wedding_rose", psf_billboard_2d | psf_always_emit, "prt_mesh_rose_a",
     50, 8, 0.02, 0.025, 1, 5,     #num_particles, life, damping, gravity_strength, turbulance_size, turbulance_strength
     (0, 1), (1, 1),        #alpha keys
     (0, 0.5), (1, 0.5),      #red keys
     (0, 0.5), (1, 0.5),      #green keys
     (0, 0.5), (1, 0.5),      #blue keys
     (0, 0.25),   (1, 0.25),    #scale keys
     (4, 4, 0.1),             #emit box size
     (0, 0, -0.9),              #emit velocity
      0.01,                        #emit dir randomness
      10,                        #rotation speed
      0,                         #rotation damping
    ),
    ("sea_foam_a", psf_turn_to_velocity | psf_always_emit|psf_randomize_size, "prt_foam_a",
     1, 3.0, 1, 0.0, 0.0, 0.0,     #num_particles, life, damping, gravity_strength, turbulance_size, turbulance_strength
     (0.7, 0.1), (1, 0.0),        #alpha keys
     (1.0, 1.0), (1, 1.0),      #red keys
     (1.0, 1.0), (1, 1.0),      #green keys
     (1.0, 1.0), (1, 1.0),      #blue keys
     (0.0, 4),   (1.0, 4.5),   #scale keys
     (10.0, 1.0, 0),           #emit box size
     (0, 1, 0),                 #emit velocity
     0.0,                       #emit dir randomness
     0,                       #rotation speed
     0.5                        #rotation damping
    ),
    ("fall_leafs_a", psf_billboard_2d | psf_always_emit, "prt_mesh_yrellow_leaf_a",
     1, 9, 0, 0.025, 4, 4,      #num_particles, life, damping, gravity_strength, turbulance_size, turbulance_strength
     (0, 1), (1, 1),            #alpha keys
     (0, 0.5), (1, 0.5),        #red keys
     (0, 0.5), (1, 0.5),        #green keys
     (0, 0.5), (1, 0.5),        #blue keys
     (0, 0.25),   (1, 0.25),    #scale keys
     (4, 4, 4),                 #emit box size
     (0, 0.01, -0.9),           #emit velocity
      0.02,                     #emit dir randomness
      15,                       #rotation speed
      0,                        #rotation damping
    ),

    # ---- SnS Gothic Lab: Industrial Smog & Gaslight Halos ----
    ("lab_chimney_plume", psf_billboard_3d|psf_global_emit_dir|psf_always_emit|psf_randomize_rotation|psf_randomize_size, "prt_mesh_smoke_1",
     14, 11.0, 0.18, -0.45, 7.5, 4.8,
     (0.12, 0.78), (1.0, 0.0),
     (0.0, 0.14), (1.0, 0.25),
     (0.0, 0.13), (1.0, 0.24),
     (0.0, 0.13), (1.0, 0.25),
     (0.0, 1.4), (1.0, 10.5),
     (0.9, 0.9, 0.3),
     (0.15, 0.08, 1.25),
     0.35,
     18,
     0.15,
    ),

    ("lab_chimney_embers", psf_billboard_3d|psf_global_emit_dir|psf_always_emit|psf_randomize_rotation|psf_randomize_size, "prt_mesh_fire_1",
     10, 2.6, 0.25, -0.65, 3.0, 2.5,
     (0.25, 0.85), (1.0, 0.0),
     (0.0, 1.0), (1.0, 0.45),
     (0.0, 0.42), (1.0, 0.08),
     (0.0, 0.08), (1.0, 0.0),
     (0.0, 0.18), (1.0, 0.04),
     (0.7, 0.7, 0.2),
     (0.1, 0.05, 1.6),
     0.55,
     120,
     0.3,
    ),

    ("lab_street_smog", psf_billboard_3d|psf_global_emit_dir|psf_always_emit|psf_randomize_rotation|psf_randomize_size, "prt_mesh_smoke_1",
     5, 14.0, 0.65, 0.02, 9.0, 3.2,
     (0.28, 0.22), (1.0, 0.0),
     (0.0, 0.24), (1.0, 0.32),
     (0.0, 0.26), (1.0, 0.33),
     (0.0, 0.25), (1.0, 0.34),
     (0.0, 4.2), (1.0, 9.5),
     (12.0, 12.0, 1.1),
     (0.22, 0.10, 0.05),
     0.25,
     6,
     0.1,
    ),

    ("lab_gaslight_halo", psf_billboard_3d|psf_global_emit_dir|psf_always_emit, "prt_mesh_fire_2",
     3, 0.9, 0.2, 0.0, 2.0, 0.0,
     (0.45, 0.55), (1.0, 0.0),
     (0.0, 1.0), (1.0, 0.95),
     (0.0, 0.65), (1.0, 0.52),
     (0.0, 0.22), (1.0, 0.15),
     (0.0, 2.4), (1.0, 2.9),
     (0.02, 0.02, 0.02),
     (0, 0, 0),
     0.0,
     0,
     0,
    ),

    ("lab_whaleoil_halo", psf_billboard_3d|psf_global_emit_dir|psf_always_emit, "prt_mesh_fire_2",
     3, 1.0, 0.2, 0.0, 2.0, 0.0,
     (0.45, 0.52), (1.0, 0.0),
     (0.0, 0.22), (1.0, 0.15),
     (0.0, 0.92), (1.0, 0.72),
     (0.0, 0.68), (1.0, 0.58),
     (0.0, 2.6), (1.0, 3.2),
     (0.02, 0.02, 0.02),
     (0, 0, 0),
     0.0,
     0,
     0,
    ),

    # ---- SRML Steampunk Showcase Visual Particles ----
    ("re_qi_qiu_huo_yan", psf_billboard_3d|psf_global_emit_dir|psf_always_emit|psf_randomize_rotation|psf_randomize_size, "prt_mesh_fire_1",
     125, 0.95, 0.3, 0.0, 15.0, 0.0,
     (0.5, 0.8), (1.0, 0.0),
     (0.5, 0.5), (1.0, 0.27),
     (0.5, 0.35), (1.0, 0.09),
     (0.5, 0.1), (1.0, 0.0),
     (0.1, 1.5), (1.0, 2.0),
     (0.05, 0.2, 0.02),
     (0.0, 0.0, 2.0),
     0.0,
     200.0,
     0.0,
    ),

    ("xiao_shuei_zheng_qi", psf_billboard_3d|psf_global_emit_dir|psf_always_emit|psf_randomize_rotation|psf_randomize_size, "prt_mesh_smoke_1",
     4, 6.0, 0.0, 0.0, 2.0, 2.0,
     (0.0, 0.25), (1.0, 0.0),
     (0.0, 1.0), (1.0, 0.8),
     (0.0, 1.0), (1.0, 0.8),
     (0.0, 1.0), (1.0, 0.8),
     (0.0, 1.2), (1.0, 3.0),
     (0.0, 0.0, 0.0),
     (0.0, 0.0, 0.5),
     0.05,
     100.0,
     0.2,
    ),

    ("yan_cong_yan_wu", psf_billboard_3d|psf_global_emit_dir|psf_always_emit|psf_randomize_rotation|psf_randomize_size, "prt_mesh_smoke_1",
     8, 8.0, 0.05, -0.4, 3.0, 30.0,
     (0.0, 1.0), (1.0, 0.0),
     (0.0, 0.03), (1.0, 0.2),
     (0.0, 0.03), (1.0, 0.2),
     (0.0, 0.03), (1.0, 0.2),
     (0.0, 5.0), (1.0, 150.0),
     (1.0, 1.0, 1.0),
     (0.0, 0.0, 15.0),
     4.0,
     40.0,
     0.3,
    ),

    ("yan_cong_yan_wu_1", psf_billboard_3d|psf_global_emit_dir|psf_always_emit|psf_randomize_rotation|psf_randomize_size, "prt_mesh_smoke_1",
     2, 4.0, 0.05, -0.2, 3.0, 30.0,
     (0.0, 1.0), (1.0, 0.0),
     (0.0, 0.08), (1.0, 0.2),
     (0.0, 0.08), (1.0, 0.2),
     (0.0, 0.08), (1.0, 0.2),
     (0.0, 2.0), (1.0, 50.0),
     (0.6, 0.6, 0.6),
     (0.0, 0.0, 5.0),
     2.5,
     30.0,
     0.3,
    ),

    ("xuan_ran_yan_wu", psf_billboard_3d|psf_global_emit_dir|psf_always_emit|psf_randomize_rotation|psf_randomize_size, "prt_mesh_smoke_1",
     15, 8.0, 0.0, -0.6, 3.0, 50.0,
     (0.0, 0.55), (1.0, 0.0),
     (0.0, 0.2), (1.0, 0.0),
     (0.0, 0.2), (1.0, 0.0),
     (0.0, 0.2), (1.0, 0.0),
     (0.0, 35.0), (0.75, 150.0),
     (11.0, 11.0, 3.5),
     (0.0, 0.0, 30.0),
     11.0,
     75.0,
     0.3,
    ),

    ("huo_xing_1", psf_billboard_3d|psf_global_emit_dir|psf_always_emit|psf_randomize_size, "prt_sparks_mesh_1",
     10, 1.5, 0.2, 0.0, 3.0, 10.0,
     (0.6, 1.0), (1.0, 1.0),
     (0.1, 0.7), (1.0, 0.7),
     (0.1, 0.5), (1.0, 0.5),
     (0.1, 0.1), (1.0, 0.1),
     (0.1, 0.07), (1.0, 0.03),
     (0.17, 0.17, 0.01),
     (0.0, 0.0, 1.0),
     0.0,
     0.0,
     0.0,
    ),

    ("huo_xing_2", psf_billboard_3d|psf_global_emit_dir|psf_always_emit|psf_randomize_size, "prt_sparks_mesh_1",
     1000, 2.5, 0.2, 0.0, 3.0, 10.0,
     (0.6, 1.0), (1.0, 1.0),
     (0.1, 0.7), (1.0, 0.7),
     (0.1, 0.5), (1.0, 0.5),
     (0.1, 0.1), (1.0, 0.1),
     (0.1, 0.17), (1.0, 0.03),
     (12.17, 12.17, 1.01),
     (0.0, 0.0, 1.0),
     0.0,
     0.0,
     0.0,
    ),

    ("pu_bu", psf_billboard_3d|psf_global_emit_dir|psf_always_emit|psf_randomize_size, "prt_mesh_smoke_1",
     100, 10.5, 0.2, 3.0, 3.0, 10.0,
     (0.6, 0.3), (1.0, 0.3),
     (0.1, 0.1), (1.0, 0.1),
     (0.1, 0.12), (1.0, 0.12),
     (0.1, 0.14), (1.0, 0.14),
     (0.1, 40.0), (1.0, 50.0),
     (2.17, 1.17, 1.01),
     (0.0, 15.0, 2.0),
     1.0,
     0.0,
     0.0,
    ),
    # === BEGIN IMPORTED WEAPON PARTICLES ===
    ("muzzle_flash", psf_billboard_2d|psf_global_emit_dir|psf_always_emit, "prt_mesh_dust_1",
     30, 0.05, 0.0, 0.0, 0.0, 0.0,
     (0.0, 1.0), (0.05, 0.8),
     (0.0, 1.0), (0.05, 1.0),
     (0.0, 0.95), (0.05, 0.9),
     (0.0, 0.5), (0.05, 0.4),
     (0.0, 0.4), (0.05, 0.7),
     (0.01, 0.01, 0.01),
     (3.0, 3.0, 0.0),
     0.0,
     200.0,
     0.5,
    ),
    ("flashpan_flash", psf_billboard_2d|psf_always_emit, "prt_mesh_fire_1",
     30, 0.05, 0.0, 0.0, 0.0, 0.0,
     (0.0, 1.0), (0.05, 0.8),
     (0.0, 1.0), (0.05, 1.0),
     (0.0, 0.95), (0.05, 0.9),
     (0.0, 0.5), (0.05, 0.4),
     (0.0, 0.4), (0.05, 0.7),
     (0.01, 0.01, 0.01),
     (0.0, 0.0, 0.0),
     0.0,
     0.0,
     0.0,
    ),
    ("rifle_smoke", psf_billboard_3d|psf_randomize_size|psf_randomize_rotation, "prtcl_dust_a",
     5, 5.0, 2.0, -0.006, 90.0, 3.3,
     (0.0, 0.45), (0.45, 0.0),
     (0.0, 0.99), (1.0, 0.99),
     (0.0, 0.99), (1.0, 0.99),
     (0.0, 0.99), (1.0, 0.99),
     (0.0, 3.45), (0.5, 12.7),
     (0.05, 0.05, 0.05),
     (0.0, 5.6, 0.0),
     0.85,
     90.0,
     0.25,
    ),
    ("rifle_sparks", psf_billboard_2d|psf_always_emit|psf_randomize_size, "prt_sparks_mesh_1",
     300, 0.10, 1.8, 0.0, 0.0, 0.0,
     (0.0, 1.0), (0.1, 1.0),
     (0.0, 0.7), (0.1, 0.7),
     (0.0, 0.5), (0.1, 0.5),
     (0.0, 0.1), (0.1, 0.1),
     (0.0, 0.07), (0.1, 0.03),
     (0.1, 0.1, 0.1),
     (0.0, 20.0, 0.0),
     0.0,
     0.0,
     0.0,
    ),
    ("sawn_off_sparks", psf_billboard_2d|psf_always_emit|psf_randomize_size, "prt_sparks_mesh_1",
     1000, 0.10, 1.8, 0.0, 0.0, 0.0,
     (0.0, 1.0), (0.1, 1.0),
     (0.0, 0.7), (0.1, 0.7),
     (0.0, 0.5), (0.1, 0.5),
     (0.0, 0.1), (0.1, 0.1),
     (0.0, 0.07), (0.1, 0.03),
     (0.2, 0.2, 0.2),
     (0.0, 20.0, 0.0),
     0.0,
     0.0,
     0.0,
    ),
    ("pistol_flare", psf_billboard_3d, "prt_mesh_fire_1",
     30, 0.20, 0.20, 0.0, 10.0, 0.0,
     (0.0, 1.0), (1.0, 0.0),
     (0.0, 1.0), (0.4, 0.7),
     (0.0, 0.5), (0.4, 0.1),
     (0.0, 0.3), (0.4, 0.2),
     (0.0, 0.4), (1.0, 1.0),
     (0.04, 0.04, 0.01),
     (0.0, 3.0, 0.0),
     0.2,
     200.0,
     0.2,
    ),
    ("pistol_smoke_large", psf_billboard_3d|psf_always_emit, "prt_mesh_dust_1",
     1, 12.0, 0.0, -0.01, 80.0, 1.0,
     (0.0, 0.30), (1.0, 0.0),
     (0.0, 0.75), (1.0, 0.55),
     (0.0, 0.75), (1.0, 0.55),
     (0.0, 0.75), (1.0, 0.55),
     (0.0, 1.5), (1.0, 6.0),
     (0.1, 0.1, 0.1),
     (0.0, 1.5, 0.0),
     0.3,
     40.0,
     0.2,
    ),
    ("musket_warp_smoke", psf_billboard_3d|psf_randomize_size|psf_randomize_rotation, "prtcl_dust_a",
     60, 4.0, 2.0, -0.002, 90.0, 1.8,
     (0.0, 0.85), (0.94, 0.0),
     (0.0, 0.20), (1.0, 0.20),
     (0.0, 0.75), (1.0, 0.75),
     (0.0, 0.40), (1.0, 0.40),
     (0.0, 2.2), (0.5, 6.5),
     (0.04, 0.04, 0.04),
     (0.0, 4.0, 0.0),
     0.7,
     70.0,
     0.4,
    ),
    ("flamer_fire", psf_billboard_3d|psf_randomize_size|psf_randomize_rotation, "prt_mesh_fire_1",
     100, 0.65, 5.0, -1.5, 5.0, 15.0,
     (0.075, 0.65), (1.0, 0.0),
     (0.0, 1.0), (0.35, 1.0),
     (0.0, 0.55), (0.35, 0.35),
     (0.0, 0.20), (0.35, 0.05),
     (0.0, 0.35), (0.8, 1.8),
     (0.02, 0.02, 0.02),
     (0.0, 15.0, 0.0),
     0.08,
     800.0,
     3.0,
    ),
    ("qiang_xie_yan_wu", psf_billboard_3d, "prtcl_dust_a",
     90, 1.5, 0.6, -0.2, 60.0, 1.5,
     (0.0, 0.75), (1.0, 0.0),
     (0.0, 0.70), (1.0, 0.40),
     (0.0, 0.70), (1.0, 0.40),
     (0.0, 0.70), (1.0, 0.40),
     (0.0, 1.5), (0.5, 8.0),
     (0.1, 0.1, 0.1),
     (0.0, 2.1, 0.0),
     0.1,
     0.0,
     0.0,
    ),
    # === END IMPORTED WEAPON PARTICLES ===
    # === BEGIN SWADIA ELECTRO PARTICLES ===
    ("green_plasma_flare", psf_billboard_3d|psf_always_emit|psf_randomize_size|psf_randomize_rotation, "swad_arc_core",
     24, 0.10, 0.10, 0.0, 4.0, 0.0,
     (0.0, 1.00), (1.0, 0.0),
     (0.0, 0.75), (1.0, 0.15),
     (0.0, 2.25), (1.0, 0.68),
     (0.0, 4.40), (1.0, 1.45),
     (0.0, 0.42), (1.0, 1.15),
     (0.02, 0.02, 0.02),
     (0.0, 1.5, 0.0),
     0.15,
     220.0,
     0.15,
    ),
    ("green_arc_sparks", psf_billboard_2d|psf_always_emit|psf_randomize_size, "prt_sparks_mesh_1",
     240, 0.22, 1.2, 2.2, 8.0, 0.4,
     (0.0, 1.00), (1.0, 0.05),
     (0.0, 0.80), (1.0, 0.15),
     (0.0, 2.35), (1.0, 0.72),
     (0.0, 4.60), (1.0, 1.45),
     (0.0, 0.085), (1.0, 0.025),
     (0.08, 0.08, 0.08),
     (0.0, 16.0, 0.0),
     0.85,
     0.0,
     0.0,
    ),
    ("green_lightning", psf_billboard_3d|psf_always_emit|psf_randomize_size|psf_randomize_rotation, "swad_arc_web",
     14, 0.13, 0.4, 0.0, 6.0, 0.2,
     (0.0, 1.00), (1.0, 0.0),
     (0.0, 0.85), (1.0, 0.15),
     (0.0, 2.40), (1.0, 0.70),
     (0.0, 4.65), (1.0, 1.45),
     (0.0, 0.48), (1.0, 1.18),
     (0.05, 0.05, 0.05),
     (0.0, 1.2, 0.0),
     0.35,
     240.0,
     0.1,
    ),
    ("green_arc_bolt", psf_billboard_3d|psf_always_emit|psf_randomize_size|psf_randomize_rotation, "swad_arc_bolt_a",
     16, 0.11, 0.3, 0.0, 4.0, 0.1,
     (0.0, 1.00), (1.0, 0.0),
     (0.0, 0.90), (1.0, 0.18),
     (0.0, 2.55), (1.0, 0.75),
     (0.0, 4.85), (1.0, 1.50),
     (0.0, 0.55), (1.0, 1.45),
     (0.04, 0.04, 0.04),
     (0.0, 3.2, 0.0),
     0.25,
     300.0,
     0.1,
    ),
    ("green_arc_bolt_branch", psf_billboard_3d|psf_always_emit|psf_randomize_size|psf_randomize_rotation, "swad_arc_bolt_b",
     14, 0.12, 0.3, 0.0, 5.0, 0.2,
     (0.0, 0.95), (1.0, 0.0),
     (0.0, 0.82), (1.0, 0.16),
     (0.0, 2.45), (1.0, 0.72),
     (0.0, 4.70), (1.0, 1.48),
     (0.0, 0.62), (1.0, 1.60),
     (0.06, 0.06, 0.06),
     (0.0, 2.6, 0.0),
     0.45,
     360.0,
     0.1,
    ),
    # === END SWADIA ELECTRO PARTICLES ===
    # === BEGIN KHERGIT WEST EXPLOSION PARTICLES ===
    ("kherg_dyna_flash", psf_billboard_3d|psf_randomize_size|psf_randomize_rotation, "prt_mesh_fire_2",
     40, 0.22, 0.2, -0.1, 4.0, 2.0,
     (0.0, 1.0), (1.0, 0.0),
     (0.0, 1.0), (1.0, 0.8),
     (0.0, 0.72), (1.0, 0.28),
     (0.0, 0.22), (1.0, 0.05),
     (0.0, 1.2), (1.0, 3.2),
     (0.15, 0.15, 0.15),
     (0.0, 0.0, 1.2),
     0.1,
     180.0,
     0.0,
    ),
    ("kherg_dyna_fire", psf_billboard_3d|psf_randomize_size|psf_randomize_rotation, "prt_mesh_fire_1",
     65, 0.55, 0.3, -0.4, 7.0, 1.5,
     (0.0, 0.90), (1.0, 0.0),
     (0.0, 1.0), (1.0, 0.55),
     (0.0, 0.50), (1.0, 0.14),
     (0.0, 0.12), (1.0, 0.02),
     (0.0, 0.7), (1.0, 2.4),
     (0.28, 0.28, 0.28),
     (0.0, 0.0, 3.4),
     0.30,
     220.0,
     0.2,
    ),
    ("kherg_dyna_sparks", psf_billboard_2d|psf_randomize_size|psf_randomize_rotation, "prt_sparks_mesh_1",
     80, 0.50, 1.4, 0.1, 10.0, 1.5,
     (0.0, 1.0), (1.0, 0.0),
     (0.0, 1.0), (1.0, 0.7),
     (0.0, 0.7), (1.0, 0.25),
     (0.0, 0.2), (1.0, 0.05),
     (0.0, 0.12), (1.0, 0.06),
     (0.2, 0.2, 0.2),
     (0.0, 0.0, 4.5),
     0.25,
     260.0,
     0.2,
    ),
    ("kherg_dyna_debris", psf_billboard_3d|psf_randomize_size|psf_randomize_rotation, "prt_mesh_mud_1",
     90, 1.0, 1.8, 0.2, 12.0, 1.8,
     (0.0, 1.0), (1.0, 0.0),
     (0.0, 0.35), (1.0, 0.25),
     (0.0, 0.28), (1.0, 0.20),
     (0.0, 0.20), (1.0, 0.15),
     (0.0, 0.20), (1.0, 0.38),
     (0.35, 0.35, 0.35),
     (0.0, 0.0, 5.5),
     0.4,
     280.0,
     0.4,
    ),
    ("kherg_dyna_smoke", psf_billboard_3d|psf_global_emit_dir|psf_randomize_size|psf_randomize_rotation, "prt_mesh_smoke_1",
     45, 1.8, 0.2, -0.35, 8.0, 0.8,
     (0.0, 0.72), (1.0, 0.0),
     (0.0, 0.30), (1.0, 0.36),
     (0.0, 0.28), (1.0, 0.34),
     (0.0, 0.26), (1.0, 0.32),
     (0.0, 0.9), (1.0, 3.4),
     (0.6, 0.6, 0.6),
     (0.0, 0.0, 2.8),
     0.4,
     160.0,
     0.5,
    ),
    ("kherg_dyna_big_flash", psf_billboard_3d|psf_randomize_size|psf_randomize_rotation, "prt_mesh_fire_2",
     70, 0.38, 0.15, -0.15, 5.0, 2.2,
     (0.0, 1.0), (1.0, 0.0),
     (0.0, 1.0), (1.0, 0.95),
     (0.0, 0.92), (1.0, 0.45),
     (0.0, 0.55), (1.0, 0.12),
     (0.0, 2.5), (1.0, 7.2),
     (0.5, 0.5, 0.35),
     (0.0, 0.0, 2.2),
     0.15,
     220.0,
     0.0,
    ),
    ("kherg_dyna_big_fire", psf_billboard_3d|psf_randomize_size|psf_randomize_rotation, "prt_mesh_fire_1",
     95, 1.05, 0.25, -0.65, 9.0, 1.8,
     (0.0, 1.0), (1.0, 0.0),
     (0.0, 1.0), (1.0, 0.75),
     (0.0, 0.68), (1.0, 0.22),
     (0.0, 0.25), (1.0, 0.04),
     (0.0, 1.8), (1.0, 6.2),
     (0.85, 0.85, 0.75),
     (0.0, 0.0, 7.5),
     0.65,
     260.0,
     0.25,
    ),
    ("kherg_dyna_big_sparks", psf_billboard_2d|psf_randomize_size|psf_randomize_rotation, "prt_sparks_mesh_1",
     120, 0.85, 1.5, 0.05, 14.0, 2.0,
     (0.0, 1.0), (1.0, 0.0),
     (0.0, 1.0), (1.0, 0.85),
     (0.0, 0.85), (1.0, 0.35),
     (0.0, 0.35), (1.0, 0.08),
     (0.0, 0.22), (1.0, 0.10),
     (0.55, 0.55, 0.45),
     (0.0, 0.0, 7.5),
     0.45,
     360.0,
     0.35,
    ),
    ("kherg_dyna_big_debris", psf_billboard_3d|psf_randomize_size|psf_randomize_rotation, "prt_mesh_mud_1",
     120, 1.6, 2.0, 0.25, 16.0, 2.2,
     (0.0, 1.0), (1.0, 0.0),
     (0.0, 0.30), (1.0, 0.20),
     (0.0, 0.24), (1.0, 0.16),
     (0.0, 0.18), (1.0, 0.12),
     (0.0, 0.45), (1.0, 0.85),
     (0.9, 0.9, 0.75),
     (0.0, 0.0, 11.0),
     0.85,
     360.0,
     0.55,
    ),
    ("kherg_dyna_big_smoke", psf_billboard_3d|psf_global_emit_dir|psf_randomize_size|psf_randomize_rotation, "prt_mesh_smoke_1",
     70, 3.6, 0.15, -0.55, 10.0, 1.0,
     (0.0, 0.95), (1.0, 0.0),
     (0.0, 0.14), (1.0, 0.24),
     (0.0, 0.12), (1.0, 0.22),
     (0.0, 0.11), (1.0, 0.20),
     (0.0, 2.4), (1.0, 8.2),
     (1.5, 1.5, 1.3),
     (0.0, 0.0, 6.8),
     0.95,
     200.0,
     0.7,
    ),
    # === END KHERGIT WEST EXPLOSION PARTICLES ===
    # === BEGIN K4 WHALING HARPOON CANNON STEAM/VAPOR PARTICLES ===
    ("k4_harpoon_steam", psf_billboard_3d|psf_randomize_size|psf_randomize_rotation, "prt_mesh_steam_1",
     160, 0.65, 1.8, -0.35, 8.0, 0.7,
     (0.05, 0.85), (1.0, 0.0),
     (0.0, 0.95), (1.0, 0.98),
     (0.0, 0.97), (1.0, 0.99),
     (0.0, 1.00), (1.0, 1.00),
     (0.0, 0.35), (1.0, 1.75),
     (0.18, 0.22, 0.18),
     (0.0, 5.2, 0.45),
     0.32,
     160.0,
     0.45,
    ),
    ("k4_harpoon_vapor_jet", psf_billboard_3d|psf_randomize_size|psf_randomize_rotation, "prt_mesh_smoke_1",
     110, 0.36, 1.4, -0.15, 6.0, 0.4,
     (0.05, 0.72), (1.0, 0.0),
     (0.0, 0.92), (1.0, 0.96),
     (0.0, 0.96), (1.0, 0.98),
     (0.0, 1.00), (1.0, 1.00),
     (0.0, 0.22), (1.0, 1.10),
     (0.10, 0.25, 0.10),
     (0.0, 10.5, 0.25),
     0.18,
     180.0,
     0.35,
    ),
    # === END K4 WHALING HARPOON CANNON STEAM/VAPOR PARTICLES ===
    # === BEGIN STEP2 PUNK OVERHAUL PARTICLES ===
    ("inq_silver_sparkle", psf_billboard_2d|psf_always_emit|psf_randomize_size, "prt_sparks_mesh_1",
     160, 0.34, 1.4, -0.05, 5.0, 0.2,
     (0.0, 1.00), (1.0, 0.0),
     (0.0, 2.10), (1.0, 1.40),
     (0.0, 2.25), (1.0, 1.65),
     (0.0, 2.60), (1.0, 2.10),
     (0.0, 0.09), (1.0, 0.03),
     (0.28, 0.28, 0.28),
     (0.0, 1.8, 0.55),
     0.65,
     0.0,
     0.0,
    ),
    ("inq_white_phosphorus_fire", psf_billboard_3d|psf_always_emit|psf_randomize_size|psf_randomize_rotation, "prt_mesh_fire_1",
     140, 0.42, 0.35, -0.15, 8.0, 0.3,
     (0.0, 0.95), (1.0, 0.0),
     (0.0, 1.65), (1.0, 0.85),
     (0.0, 2.15), (1.0, 1.25),
     (0.0, 2.45), (1.0, 1.60),
     (0.0, 0.32), (1.0, 1.15),
     (0.16, 0.22, 0.16),
     (0.0, 9.5, 0.45),
     0.45,
     160.0,
     0.35,
    ),
    ("inq_censer_incense", psf_billboard_3d|psf_global_emit_dir|psf_randomize_size|psf_randomize_rotation, "prt_mesh_smoke_1",
     9, 0.55, 0.6, -0.15, 3.0, 0.35,
     (0.0, 0.22), (1.0, 0.0),
     (0.0, 1.10), (1.0, 0.85),
     (0.0, 0.94), (1.0, 0.72),
     (0.0, 0.60), (1.0, 0.42),
     (0.0, 0.14), (1.0, 0.42),
     (0.10, 0.10, 0.08),
     (0.0, 0.15, 0.85),
     0.25,
     60.0,
     0.25,
    ),
    ("inq_steam_exhaust", psf_billboard_3d|psf_global_emit_dir|psf_always_emit|psf_randomize_size|psf_randomize_rotation, "prt_mesh_smoke_1",
     32, 0.42, 1.2, -0.35, 6.0, 0.4,
     (0.0, 0.40), (1.0, 0.0),
     (0.0, 0.98), (1.0, 0.95),
     (0.0, 0.99), (1.0, 0.96),
     (0.0, 1.00), (1.0, 1.00),
     (0.0, 0.18), (1.0, 0.72),
     (0.18, 0.18, 0.12),
     (0.0, -1.2, 5.2),
     0.45,
     180.0,
     0.35,
    ),
    ("arkham_sonic_ring", psf_billboard_3d|psf_always_emit|psf_randomize_size|psf_randomize_rotation, "swad_arc_core",
     36, 0.26, 0.15, 0.0, 2.0, 0.05,
     (0.0, 0.88), (0.6, 0.45),
     (0.0, 0.65), (1.0, 0.18),
     (0.0, 2.15), (1.0, 0.85),
     (0.0, 3.80), (1.0, 1.85),
     (0.0, 0.22), (1.0, 1.65),
     (0.04, 0.04, 0.04),
     (0.0, 14.0, 0.0),
     0.08,
     180.0,
     0.05,
    ),
    ("arkham_rf_wave_ring", psf_billboard_3d|psf_always_emit|psf_randomize_rotation, "swad_arc_web",
     28, 0.30, 0.08, 0.0, 1.5, 0.0,
     (0.0, 0.92), (1.0, 0.0),
     (0.0, 0.95), (1.0, 0.30),
     (0.0, 2.35), (1.0, 1.15),
     (0.0, 3.40), (1.0, 2.10),
     (0.0, 0.16), (1.0, 1.50),
     (0.02, 0.02, 0.02),
     (0.0, 18.0, 0.0),
     0.04,
     260.0,
     0.05,
    ),
    ("arkham_rf_harmonic_shimmer", psf_billboard_2d|psf_always_emit|psf_randomize_size, "prt_sparks_mesh_1",
     64, 0.22, 0.6, 0.0, 5.0, 0.2,
     (0.0, 0.95), (1.0, 0.0),
     (0.0, 1.40), (1.0, 0.40),
     (0.0, 2.25), (1.0, 1.25),
     (0.0, 3.60), (1.0, 2.20),
     (0.0, 0.07), (1.0, 0.02),
     (0.18, 0.18, 0.18),
     (0.0, 11.0, 0.0),
     0.65,
     0.0,
     0.0,
    ),
    ("inq_sulfur_cloud", psf_billboard_3d|psf_global_emit_dir|psf_randomize_size|psf_randomize_rotation, "prt_mesh_smoke_1",
     42, 2.60, 0.45, -0.18, 7.0, 0.5,
     (0.0, 0.34), (1.0, 0.0),
     (0.0, 0.86), (1.0, 0.64),
     (0.0, 0.78), (1.0, 0.54),
     (0.0, 0.18), (1.0, 0.14),
     (0.0, 0.55), (1.0, 2.35),
     (1.10, 1.10, 0.35),
     (0.0, 0.0, 1.4),
     0.55,
     120.0,
     0.4,
    ),
    ("k2_diesel_mud_clods", psf_billboard_3d|psf_global_emit_dir|psf_always_emit|psf_randomize_size|psf_randomize_rotation, "prt_mesh_mud_1",
     120, 0.55, 0.8, 0.95, 5.0, 0.3,
     (0.0, 0.95), (1.0, 0.0),
     (0.0, 0.28), (1.0, 0.20),
     (0.0, 0.21), (1.0, 0.15),
     (0.0, 0.15), (1.0, 0.10),
     (0.0, 0.18), (1.0, 0.36),
     (0.35, 0.30, 0.12),
     (0.0, -3.8, 3.6),
     1.25,
     220.0,
     0.25,
    ),
    ("k2_diesel_wheel_sparks", psf_billboard_2d|psf_global_emit_dir|psf_always_emit|psf_randomize_size, "prt_sparks_mesh_1",
     180, 0.28, 1.0, 0.85, 6.0, 0.2,
     (0.0, 1.00), (1.0, 0.0),
     (0.0, 2.40), (1.0, 1.60),
     (0.0, 1.45), (1.0, 0.55),
     (0.0, 0.38), (1.0, 0.10),
     (0.0, 0.08), (1.0, 0.025),
     (0.32, 0.25, 0.12),
     (0.0, -4.5, 2.8),
     1.65,
     0.0,
     0.0,
    ),
    ("k2_diesel_black_exhaust", psf_billboard_3d|psf_global_emit_dir|psf_always_emit|psf_randomize_size|psf_randomize_rotation, "prt_mesh_smoke_1",
     45, 1.05, 0.65, -0.35, 8.0, 0.6,
     (0.0, 0.42), (1.0, 0.0),
     (0.0, 0.04), (1.0, 0.02),
     (0.0, 0.04), (1.0, 0.02),
     (0.0, 0.04), (1.0, 0.02),
     (0.0, 0.28), (1.0, 1.35),
     (0.22, 0.22, 0.12),
     (0.0, -1.8, 4.2),
     0.65,
     160.0,
     0.45,
    ),
        ("k3_brass_furnace_fire", psf_billboard_3d|psf_global_emit_dir|psf_always_emit|psf_randomize_size|psf_randomize_rotation, "prt_mesh_fire_1",
     60, 0.65, 0.25, -0.05, 6.0, 0.2,
     (0.12, 0.88), (1.0, 0.0),
     (0.0, 1.0), (1.0, 0.82),
     (0.0, 0.56), (1.0, 0.16),
     (0.0, 0.10), (1.0, 0.0),
     (0.0, 0.22), (1.0, 0.40),
     (0.14, 0.22, 0.14),
     (0.0, 0.0, 0.45),
     0.18,
     160.0,
     0.5,
    ),
    ("k3_brass_furnace_extinguish_smoke", psf_billboard_3d|psf_global_emit_dir|psf_randomize_size|psf_randomize_rotation, "prt_mesh_smoke_1",
     80, 2.20, 0.55, -0.25, 8.0, 0.4,
     (0.0, 0.72), (1.0, 0.0),
     (0.0, 0.24), (1.0, 0.09),
     (0.0, 0.22), (1.0, 0.08),
     (0.0, 0.20), (1.0, 0.08),
     (0.0, 0.36), (1.0, 1.90),
     (0.26, 0.34, 0.12),
     (0.0, 0.0, 1.45),
     0.45,
     90.0,
     0.5,
    ),
    ("k1_air_rifle_mist", psf_billboard_3d|psf_randomize_size|psf_randomize_rotation, "prt_mesh_smoke_1",
     24, 0.28, 3.2, -0.05, 1.5, 0.15,
     (0.0, 0.36), (1.0, 0.0),
     (0.0, 0.90), (1.0, 0.96),
     (0.0, 0.95), (1.0, 0.99),
     (0.0, 1.00), (1.0, 1.00),
     (0.0, 0.06), (1.0, 0.34),
     (0.02, 0.04, 0.02),
     (0.0, 2.8, 0.0),
     0.35,
     80.0,
     0.5,
    ),
    ("soh_mg_fire", psf_billboard_3d|psf_global_emit_dir|psf_randomize_size, "prt_sparks_mesh_1",
     120, 0.22, 0.25, -0.02, 20.0, 0.6,
     (0.0, 1.0), (1.0, 0.0),
     (0.0, 2.0), (1.0, 1.2),
     (0.0, 1.3), (1.0, 0.45),
     (0.0, 0.35), (1.0, 0.05),
     (0.0, 0.14), (1.0, 0.04),
     (0.06, 0.08, 0.06),
     (0.0, 4.0, 0.2),
     1.2,
     0.0,
     0.0,
    ),
    ("soh_mg_smoke", psf_billboard_3d|psf_global_emit_dir|psf_randomize_size|psf_randomize_rotation, "prtcl_dust_a",
     40, 2.4, 1.8, -0.08, 30.0, 1.4,
     (0.0, 0.48), (1.0, 0.0),
     (0.0, 0.78), (1.0, 0.60),
     (0.0, 0.76), (1.0, 0.58),
     (0.0, 0.72), (1.0, 0.55),
     (0.0, 0.22), (1.0, 1.45),
     (0.10, 0.14, 0.10),
     (0.0, 2.2, 0.5),
     0.65,
     70.0,
     0.5,
    ),
    # === END STEP2 PUNK OVERHAUL PARTICLES ===

    # === SNS MIGRATION PARTICLE ===
    ("musket_smoke", psf_billboard_2d, "prtcl_dust_a", 90, 2.500000, 0.600000, -0.200000, 60.000000, 1.500000, (0.000000, 0.750000), (1.000000, 0.000000), (0.000000, 0.700000), (1.000000, 0.400000), (0.000000, 0.700000), (1.000000, 0.400000), (0.000000, 0.700000), (1.000000, 0.400000), (0.000000, 1.500000), (0.500000, 11.000000), (0.100000, 0.100000, 0.100000), (0.000000, 4.000000, 0.000000), 0.100000, 0.000000, 0.000000),
    ("vodka_glass_shatter", psf_billboard_3d|psf_global_emit_dir|psf_randomize_size|psf_randomize_rotation, "prt_sparks_mesh_1",
     210, 0.72, 0.30, 1.15, 6.0, 0.05,
     (0.0, 1.00), (1.0, 0.0),
     (0.0, 0.92), (1.0, 0.78),
     (0.0, 0.98), (1.0, 0.88),
     (0.0, 1.00), (1.0, 0.95),
     (0.0, 0.11), (1.0, 0.05),
     (0.14, 0.14, 0.14),
     (0.0, 0.0, 2.9),
     2.8,
     280.0,
     0.85,
    ),
    ("shotgun_buckshot_pellets", psf_billboard_3d|psf_randomize_size, "prt_sparks_mesh_1",
     240, 0.34, 0.12, 0.0, 10.0, 0.0,
     (0.0, 1.0), (1.0, 0.0),
     (0.0, 2.4), (1.0, 1.5),
     (0.0, 1.6), (1.0, 0.55),
     (0.0, 0.45), (1.0, 0.08),
     (0.0, 0.13), (1.0, 0.05),
     (0.10, 0.14, 0.10),
     (0.0, 17.5, 0.0),
     3.8,
     0.0,
     0.0,
    ),
    ("shotgun_heavy_sparks", psf_billboard_3d|psf_randomize_size, "prt_sparks_mesh_1",
     190, 0.40, 0.45, 0.35, 10.0, 0.1,
     (0.0, 1.0), (1.0, 0.0),
     (0.0, 2.6), (1.0, 1.4),
     (0.0, 1.45), (1.0, 0.35),
     (0.0, 0.25), (1.0, 0.02),
     (0.0, 0.16), (1.0, 0.04),
     (0.08, 0.12, 0.08),
     (0.0, 9.5, 0.3),
     2.8,
     0.0,
     0.0,
    ),
    ("shotgun_dark_smoke", psf_billboard_3d|psf_randomize_size|psf_randomize_rotation, "prt_mesh_smoke_1",
     120, 2.25, 1.6, -0.18, 22.0, 0.9,
     (0.0, 0.78), (1.0, 0.0),
     (0.0, 0.26), (1.0, 0.14),
     (0.0, 0.25), (1.0, 0.14),
     (0.0, 0.24), (1.0, 0.13),
     (0.0, 0.34), (1.0, 1.95),
     (0.16, 0.22, 0.16),
     (0.0, 5.2, 0.35),
     1.25,
     110.0,
     0.5,
    ),
    # === Barbed Wire Poison Gas Particle Systems ===
    ("poison_smoke_big", psf_billboard_3d|psf_global_emit_dir|psf_always_emit|psf_randomize_rotation|psf_randomize_size, "prt_mesh_smoke_1",
     30, 2.0, 0.3, -1.0, 50.0, 10.0,
     (0.5, 0.15), (1.0, 0.0),
     (0.2, 0.20), (1.0, 0.10),
     (0.2, 0.30), (1.0, 0.20),
     (0.2, 0.20), (1.0, 0.10),
     (0.0, 6.0),  (1.0, 8.0),
     (2.0, 2.0, 1.0),
     (0.0, 0.0, 5.0),
     0.0,
     0.0,
     0.1,
    ),
    ("yew_poison_smoke", psf_billboard_3d|psf_global_emit_dir|psf_always_emit, "prt_mesh_smoke_1",
     25, 3.0, 1.0, -0.1, 4.0, 4.0,
     (0.0, 0.55), (1.0, 0.35),
     (0.0, 0.20), (1.0, 0.20),
     (0.0, 0.30), (1.0, 0.30),
     (0.0, 0.20), (1.0, 0.20),
     (0.0, 2.5),  (1.0, 4.0),
     (5.0, 5.0, 0.1),
     (0.0, 0.01, -0.01),
     0.02,
     15.0,
     0.0,
    ),
    ("gas_leak", psf_billboard_3d|psf_always_emit|psf_randomize_rotation, "prt_mesh_steam_1",
     15, 1.0, 3.0, -0.3, 0.0, 0.0,
     (0.5, 0.20), (1.0, 0.0),
     (0.0, 1.00), (1.0, 0.10),
     (0.0, 1.00), (1.0, 0.10),
     (0.0, 1.00), (1.0, 0.10),
     (0.0, 0.20), (0.9, 0.50),
     (0.0, 0.0, 0.0),
     (0.0, -1.0, 0.0),
     0.0,
     100.0,
     15.5,
    ),
    ("map_poison_mist", psf_billboard_3d|psf_global_emit_dir|psf_always_emit, "prt_mesh_dust_1",
     1, 1.0, 0.0, 0.0, 0.0, 0.0,
     (0.5, 0.50), (1.0, 0.50),
     (0.5, 0.50), (1.0, 0.50),
     (0.5, 0.70), (1.0, 0.50),
     (0.5, 0.50), (1.0, 0.50),
     (0.0, 25.0), (1.0, 25.0),
     (6.0, 6.0, 3.0),
     (0.0, 0.0, 0.0),
     0.0,
     0.0,
     0.0,
    ),
    # === 4m Persistent Chemical Cloud Burst Variants (based on psys_inq_sulfur_cloud) ===
    ("k2_lime_sulfur_cloud", psf_billboard_3d|psf_global_emit_dir|psf_randomize_size|psf_randomize_rotation, "prt_mesh_smoke_1",
     48, 2.80, 0.45, -0.14, 7.0, 0.6,
     (0.0, 0.72), (1.0, 0.0),
     (0.0, 0.68), (1.0, 0.48),
     (0.0, 0.82), (1.0, 0.62),
     (0.0, 0.16), (1.0, 0.12),
     (0.0, 0.85), (1.0, 3.10),
     (2.20, 2.20, 0.45),
     (0.0, 0.0, 1.1),
     0.55,
     110.0,
     0.4,
    ),
    ("k4_naval_stinkpot_cloud", psf_billboard_3d|psf_global_emit_dir|psf_randomize_size|psf_randomize_rotation, "prt_mesh_smoke_1",
     48, 2.80, 0.45, -0.16, 7.5, 0.6,
     (0.0, 0.76), (1.0, 0.0),
     (0.0, 0.42), (1.0, 0.25),
     (0.0, 0.24), (1.0, 0.16),
     (0.0, 0.36), (1.0, 0.22),
     (0.0, 0.85), (1.0, 3.10),
     (2.20, 2.20, 0.45),
     (0.0, 0.0, 1.2),
     0.60,
     115.0,
     0.4,
    ),
    ("k5_tear_gas_cloud", psf_billboard_3d|psf_global_emit_dir|psf_randomize_size|psf_randomize_rotation, "prt_mesh_smoke_1",
     48, 2.80, 0.45, -0.12, 6.5, 0.5,
     (0.0, 0.66), (1.0, 0.0),
     (0.0, 0.74), (1.0, 0.62),
     (0.0, 0.82), (1.0, 0.72),
     (0.0, 0.92), (1.0, 0.84),
     (0.0, 0.85), (1.0, 3.10),
     (2.20, 2.20, 0.45),
     (0.0, 0.0, 1.0),
     0.50,
     100.0,
     0.4,
    ),
    ("k5_chlorine_gas_cloud", psf_billboard_3d|psf_global_emit_dir|psf_randomize_size|psf_randomize_rotation, "prt_mesh_smoke_1",
     52, 2.90, 0.45, -0.12, 8.0, 0.6,
     (0.0, 0.76), (1.0, 0.0),
     (0.0, 0.32), (1.0, 0.20),
     (0.0, 0.78), (1.0, 0.56),
     (0.0, 0.22), (1.0, 0.14),
     (0.0, 0.90), (1.0, 3.30),
     (2.30, 2.30, 0.50),
     (0.0, 0.0, 1.1),
     0.55,
     110.0,
     0.4,
    ),
    # === BEGIN AVFX GORE / DECAPITATION / BALLISTIC / UNDEAD / HOLY PARTICLES ===
    # 1. AWOIAF Decapitation Arterial Blood Fountain (exact upward spray + gravity arc)
    ("avfx_decap_blood", psf_billboard_3d|psf_randomize_size|psf_randomize_rotation, "prt_mesh_blood_3",
     320, 1.15, 1.0, 1.15, 1.0, 4.5,
     (0.08, 0.78), (1.0, 0.12),
     (0.10, 0.48), (1.0, 0.08),
     (1.0, 0.04), (1.0, 0.03),
     (1.0, 0.04), (1.0, 0.03),
     (0.08, 0.22), (0.45, 0.78),
     (0.16, 0.16, 0.16),
     (0.0, 0.0, 3.1),
     0.18,
     90.0,
     0.1,
    ),
    # 2. FEOD Heavy Crit / Gore Blood Splash (psys_boom_blood_biubiu tuned)
    ("avfx_boom_blood", psf_billboard_3d|psf_global_emit_dir|psf_randomize_size|psf_randomize_rotation, "prt_mesh_blood_3",
     420, 0.72, 0.25, 0.35, 4.0, 0.2,
     (0.0, 0.72), (0.85, 0.0),
     (0.1, 0.56), (1.0, 0.28),
     (0.1, 0.05), (1.0, 0.03),
     (0.1, 0.05), (1.0, 0.03),
     (0.0, 0.16), (1.0, 0.62),
     (0.10, 0.10, 0.10),
     (0.0, 0.0, 0.9),
     0.85,
     140.0,
     0.2,
    ),
    # 3. WSC Ballistic Musket/Bullet Impact Dust+Smoke Puff
    ("avfx_musket_hit", psf_billboard_3d|psf_global_emit_dir|psf_randomize_size|psf_randomize_rotation, "prtcl_dust_a",
     260, 0.65, 2.2, 0.12, 2.0, 0.4,
     (0.0, 0.55), (1.0, 0.0),
     (0.0, 0.72), (1.0, 0.52),
     (0.0, 0.68), (1.0, 0.48),
     (0.0, 0.62), (1.0, 0.44),
     (0.0, 0.18), (1.0, 0.85),
     (0.08, 0.08, 0.08),
     (0.0, 0.0, 0.65),
     0.95,
     90.0,
     0.4,
    ),
    # 4. Daggerfall Bullet Ricochet / Heavy Steel Clash Sparks
    ("avfx_gun_sparks", psf_billboard_3d|psf_turn_to_velocity|psf_randomize_size, "prt_sparks_mesh_1",
     180, 0.42, 0.6, 1.4, 0.0, 0.0,
     (0.0, 1.0), (1.0, 0.0),
     (0.0, 1.0), (1.0, 0.95),
     (0.0, 0.85), (1.0, 0.45),
     (0.0, 0.45), (1.0, 0.10),
     (0.0, 0.12), (1.0, 0.03),
     (0.04, 0.04, 0.04),
     (0.0, 0.0, 2.2),
     1.2,
     0.0,
     0.0,
    ),
    # 5. WSC Skeleton / Undead Bone-Ash Dust (replaces red blood on corporeal undead!)
    ("avfx_skeleton_blood", psf_billboard_3d|psf_randomize_size|psf_randomize_rotation, "prt_mesh_dust_1",
     220, 0.85, 2.4, 0.35, 3.0, 0.4,
     (0.0, 0.68), (1.0, 0.0),
     (0.0, 0.78), (1.0, 0.55),
     (0.0, 0.74), (1.0, 0.52),
     (0.0, 0.66), (1.0, 0.46),
     (0.0, 0.18), (1.0, 0.58),
     (0.08, 0.12, 0.08),
     (0.0, 0.3, 0.6),
     0.95,
     110.0,
     0.3,
    ),
    # 6. CoMM Dark Corrupted Undead/Demon Ichor Mist (vampire_smoke tuned)
    ("avfx_undead_ichor", psf_billboard_3d|psf_randomize_size|psf_randomize_rotation, "prt_mesh_smoke_1",
     180, 0.90, 1.8, -0.15, 2.5, 0.5,
     (0.0, 0.62), (1.0, 0.0),
     (0.0, 0.30), (1.0, 0.10),
     (0.0, 0.06), (1.0, 0.04),
     (0.0, 0.08), (1.0, 0.06),
     (0.0, 0.22), (1.0, 0.75),
     (0.10, 0.10, 0.10),
     (0.0, 0.0, 0.7),
     0.75,
     80.0,
     0.3,
    ),
    # 7. Incorporeal Ghost / Wraith Pale Ectoplasm Mist
    ("avfx_ghost_mist", psf_billboard_3d|psf_randomize_size|psf_randomize_rotation, "prt_mesh_smoke_1",
     160, 0.95, 1.5, -0.25, 3.0, 0.6,
     (0.0, 0.58), (1.0, 0.0),
     (0.0, 0.55), (1.0, 0.28),
     (0.0, 0.78), (1.0, 0.45),
     (0.0, 0.88), (1.0, 0.55),
     (0.0, 0.24), (1.0, 0.88),
     (0.14, 0.14, 0.14),
     (0.0, 0.0, 0.8),
     0.8,
     65.0,
     0.2,
    ),
    # 8. Phantasy Darkness Wraith Smoke Burst
    ("avfx_darkness", psf_billboard_3d|psf_randomize_size|psf_randomize_rotation, "prt_mesh_smoke_1",
     140, 1.05, 1.4, -0.20, 3.0, 0.6,
     (0.0, 0.72), (1.0, 0.0),
     (0.0, 0.06), (1.0, 0.02),
     (0.0, 0.06), (1.0, 0.02),
     (0.0, 0.10), (1.0, 0.04),
     (0.0, 0.30), (1.0, 1.05),
     (0.15, 0.15, 0.15),
     (0.0, 0.0, 0.75),
     0.85,
     70.0,
     0.3,
    ),
    # 9. Daggerfall Holy / Anti-Demon Sanctifying Sparks
    ("avfx_holy_blade", psf_billboard_3d|psf_randomize_size|psf_randomize_rotation, "prt_sparks_mesh_1",
     140, 0.55, 0.9, -0.35, 1.5, 0.4,
     (0.0, 0.95), (1.0, 0.0),
     (0.0, 1.0), (1.0, 0.95),
     (0.0, 0.92), (1.0, 0.72),
     (0.0, 0.55), (1.0, 0.20),
     (0.0, 0.18), (1.0, 0.06),
     (0.10, 0.10, 0.10),
     (0.0, 0.0, 1.6),
     0.9,
     90.0,
     0.2,
    ),
    # === END AVFX PARTICLES ===
    # === BEGIN AVFX SCAVENGED GAS / SHOTGUN / SKULL-CRUSH PARTICLES ===
    # Source mods: wind of the war-fix30.3 (WotW), WSC_mistletoe (WSC), FEOD, Gothic, Daggerfall
    # All 100% Native/Loaded particle meshes (zero custom BRF/shader risk on Linux OpenGL).

    # --- A. Poison / Chemical Gas Pack (WotW + WSC + Gothic; 50% diluted translucent smoke) ---
    # [WotW] psys_poison_cloud: heavy toxic green ground-hugging gas cloud
    ("avfx_wotw_poison_cloud", psf_billboard_3d|psf_randomize_rotation|psf_randomize_size|psf_2d_turbulance, "prt_mesh_dust_1",
     15, 2.0, 10.0, 0.05, 10.0, 39.0,
     (0.3, 0.50), (1.0, 0.15),
     (0.3, 0.1), (1.0, 0.1),
     (0.3, 0.9), (1.0, 0.9),
     (0.3, 0.3), (1.0, 0.3),
     (0.0, 2.0), (1.0, 3.7),
     (0.2, 0.4, 0.1),
     (0.0, 0.0, 1.0),
     2.0,
     0.0,
     0.0,
    ),
    # [WotW] psys_items_poison_cloud: compact held & flying canister poison mist trail
    ("avfx_wotw_items_poison_cloud", psf_billboard_3d|psf_randomize_rotation|psf_randomize_size|psf_2d_turbulance|psf_always_emit, "prt_mesh_dust_1",
     15, 1.2, 10.0, 0.05, 10.0, 39.0,
     (0.3, 0.55), (1.0, 0.0),
     (0.5, 0.1), (1.0, 0.0),
     (0.5, 1.0), (1.0, 0.2),
     (0.5, 0.0), (1.0, 0.0),
     (0.0, 0.15), (0.4, 0.30),
     (0.03, 0.08, 0.03),
     (0.0, 0.0, 0.5),
     0.1,
     200.0,
     0.0,
    ),
    # [WotW] psys_poison_smoke_small: compact green choking mist puff for unmasked victims
    ("avfx_wotw_poison_smoke_small", psf_billboard_3d|psf_global_emit_dir|psf_randomize_rotation|psf_randomize_size, "prt_mesh_dust_1",
     10, 0.45, 5.0, -0.3, 1.0, 1.0,
     (0.1, 0.40), (1.0, 0.0),
     (0.3, 0.1), (1.0, 0.1),
     (0.3, 0.9), (1.0, 0.9),
     (0.3, 0.3), (1.0, 0.3),
     (0.0, 0.25), (1.0, 1.2),
     (0.1, 0.1, 0.4),
     (0.0, 0.0, 0.1),
     2.0,
     2.0,
     0.3,
    ),
    # [WotW] psys_element_burst_poisoning: explosive radial toxic detonation ring
    ("avfx_wotw_element_burst_poison", psf_billboard_3d|psf_global_emit_dir|psf_randomize_rotation|psf_randomize_size, "prt_mesh_smoke_1",
     50, 0.65, 0.2, 0.0, 10.0, 10.0,
     (0.3, 0.35), (1.0, 0.0),
     (0.3, 0.1), (1.0, 0.1),
     (0.3, 0.9), (1.0, 0.9),
     (0.3, 0.3), (1.0, 0.3),
     (0.0, 1.0), (1.0, 4.0),
     (0.9, 0.9, 0.1),
     (1.0, 1.0, 0.1),
     2.0,
     200.0,
     0.5,
    ),
    # [WotW] psys_poison_enchantment_sparks: drifting corrosive green acid droplets/sparks
    ("avfx_wotw_poison_sparks", psf_billboard_drop|psf_global_emit_dir|psf_always_emit, "prt_sparks_mesh_1",
     4, 2.2, 0.5, 0.0, 0.1, 1.0,
     (0.1, 0.8), (1.0, 0.0),
     (0.1, 0.5), (1.0, 0.6),
     (0.0, 1.0), (1.0, 1.0),
     (0.1, 0.0), (0.5, 0.1),
     (0.1, 0.05), (1.0, 0.07),
     (0.11, 0.11, 0.11),
     (0.0, 0.0, 0.0),
     0.05,
     0.0,
     0.0,
    ),
    # [WotW] psys_torch_fire_2: crisp compact handheld/flying burning wick & censer ember flame
    ("avfx_wotw_torch_fire_2", psf_billboard_3d|psf_global_emit_dir|psf_always_emit|psf_randomize_rotation|psf_randomize_size, "prt_mesh_fire_1",
     25, 0.18, 0.8, 0.03, 5.0, 0.0,
     (0.2, 0.8), (1.0, 0.0),
     (0.2, 1.0), (1.0, 0.9),
     (0.2, 0.7), (1.0, 0.3),
     (0.2, 0.2), (1.0, 0.0),
     (0.0, 0.15), (0.4, 0.30),
     (0.04, 0.04, 0.01),
     (0.0, 0.0, 0.5),
     0.0,
     50.0,
     0.5,
    ),
    # [WotW] psys_burning_smoke: oily pitch-black firebomb/stinkpot smoke (50% diluted)
    ("avfx_wotw_burning_smoke", psf_billboard_3d|psf_global_emit_dir, "prt_mesh_smoke_1",
     10, 0.65, 0.2, -0.3, 10.0, 0.1,
     (0.5, 0.25), (1.0, 0.0),
     (0.0, 0.0), (1.0, 0.0),
     (0.0, 0.0), (1.0, 0.0),
     (0.0, 0.0), (1.0, 0.0),
     (0.0, 0.5), (0.8, 3.2),
     (1.0, 1.0, 0.6),
     (0.0, 0.0, 1.5),
     0.1,
     0.0,
     0.0,
    ),
    # [WSC] psys_arrow_fire: burning firebomb flame trail & brief ground fire wisps
    ("avfx_wsc_arrow_fire", psf_billboard_3d|psf_global_emit_dir|psf_always_emit|psf_randomize_rotation|psf_randomize_size, "prt_mesh_fire_1",
     100, 1.1, 0.2, 0.03, 10.0, 10.0,
     (0.5, 0.8), (1.0, 0.0),
     (0.5, 1.0), (1.0, 0.9),
     (0.5, 0.7), (1.0, 0.3),
     (0.5, 0.2), (1.0, 0.0),
     (0.0, 0.15), (0.4, 0.35),
     (0.04, 0.04, 0.01),
     (0.0, 0.0, 0.5),
     0.0,
     200.0,
     0.5,
    ),
    # [WSC] psys_arrow_smoke: compact flying parabola dark smoke trail
    ("avfx_wsc_arrow_smoke", psf_billboard_3d|psf_global_emit_dir|psf_always_emit, "prtcl_dust_a",
     35, 1.1, 0.2, -0.2, 10.0, 0.1,
     (0.5, 0.20), (1.0, 0.0),
     (0.0, 0.2), (1.0, 0.1),
     (0.0, 0.2), (1.0, 0.09),
     (0.0, 0.2), (1.0, 0.08),
     (0.0, 0.4), (0.8, 1.8),
     (0.08, 0.08, 0.08),
     (0.0, 0.0, 1.0),
     0.1,
     0.0,
     0.0,
    ),
    # [WSC] psys_arrow_fire_sparks: glowing amber/golden sulfur censer ember sparks
    ("avfx_wsc_arrow_fire_sparks", psf_billboard_3d|psf_global_emit_dir|psf_always_emit|psf_randomize_size, "prt_sparks_mesh_1",
     30, 1.5, 0.2, 0.0, 10.0, 0.02,
     (0.66, 1.0), (1.0, 0.0),
     (0.1, 0.7), (1.0, 0.7),
     (0.1, 0.5), (1.0, 0.5),
     (0.1, 0.1), (1.0, 0.1),
     (0.1, 0.05), (1.0, 0.05),
     (0.1, 0.1, 0.1),
     (0.0, 0.0, 0.9),
     0.0,
     0.0,
     0.0,
    ),
    # [WSC] psys_fungus_smoke_big: K2 Lime-Sulfur billowing yellow-green toxic smoke (50% diluted)
    ("avfx_wsc_fungus_smoke_big", psf_billboard_3d|psf_global_emit_dir|psf_randomize_rotation|psf_randomize_size, "prt_mesh_smoke_1",
     30, 2.0, 0.3, -0.35, 50.0, 10.0,
     (0.0, 0.36), (0.94, 0.0),
     (0.0, 0.61), (1.0, 0.61),
     (0.0, 1.0), (1.0, 1.0),
     (0.0, 0.2), (1.0, 0.2),
     (0.0, 2.4), (1.0, 4.2),
     (2.0, 2.0, 0.5),
     (0.0, 0.0, 1.2),
     0.2,
     0.0,
     0.1,
    ),
    # [WSC] psys_purple_smoke_big: K4 Naval Stinkpot noxious alchemical violet-black smog (50% diluted)
    ("avfx_wsc_purple_smoke_big", psf_billboard_3d|psf_global_emit_dir|psf_randomize_rotation|psf_randomize_size, "prt_mesh_smoke_1",
     30, 2.0, 0.3, -0.35, 50.0, 10.0,
     (0.5, 0.16), (1.0, 0.0),
     (0.0, 0.568), (1.0, 0.568),
     (0.0, 0.0), (1.0, 0.0),
     (0.0, 0.721), (1.0, 0.721),
     (0.0, 2.4), (1.0, 4.2),
     (2.0, 2.0, 0.5),
     (0.0, 0.0, 1.2),
     0.2,
     0.0,
     0.1,
    ),
    # [WSC] psys_white_smoke_big: K5 Police Tear Gas clean white vapor fog (50% diluted)
    ("avfx_wsc_white_smoke_big", psf_billboard_3d|psf_global_emit_dir|psf_randomize_rotation|psf_randomize_size, "prt_mesh_smoke_1",
     40, 2.0, 0.3, -0.25, 50.0, 10.0,
     (0.0, 0.29), (0.95, 0.0),
     (1.0, 0.92), (1.0, 0.88),
     (1.0, 0.95), (1.0, 0.90),
     (1.0, 1.0), (1.0, 0.95),
     (0.0, 2.2), (1.0, 4.0),
     (2.0, 2.0, 0.5),
     (0.0, 0.0, 1.0),
     0.2,
     0.0,
     0.1,
    ),
    # [WSC] psys_warpstone_smoke_big: K5 Chlorine Mine lethal emerald-green gas wall (50% diluted)
    ("avfx_wsc_warpstone_smoke_big", psf_billboard_3d|psf_global_emit_dir|psf_randomize_rotation|psf_randomize_size, "prt_mesh_smoke_1",
     30, 2.2, 0.3, -0.20, 50.0, 10.0,
     (0.0, 0.39), (0.94, 0.0),
     (0.0, 0.2), (1.0, 0.2),
     (0.0, 0.7), (1.0, 0.7),
     (0.0, 0.4), (1.0, 0.4),
     (0.0, 2.5), (1.0, 4.4),
     (2.2, 2.2, 0.45),
     (0.0, 0.0, 0.9),
     0.2,
     0.0,
     0.1,
    ),
    # [WSC] psys_nurgle_magic_smoke: horizontal ground-creeping olive-green miasma blanket (50% diluted)
    ("avfx_wsc_nurgle_smoke", psf_billboard_3d|psf_global_emit_dir, "prtcl_dust_a",
     60, 2.6, 0.8, 0.05, 60.0, 1.5,
     (0.0, 0.32), (1.0, 0.0),
     (0.0, 0.3), (1.0, 0.3),
     (0.0, 0.6), (1.0, 0.6),
     (0.0, 0.0), (1.0, 0.0),
     (0.0, 4.0), (1.0, 15.0),
     (2.0, 2.0, 0.25),
     (2.2, 2.2, 0.0),
     0.5,
     0.0,
     0.0,
    ),
    # [WSC] psys_game_hoof_dust_yellow: K1 Toledo Sulfur Censer yellow brimstone dust cloud (50% diluted)
    ("avfx_wsc_yellow_dust", psf_billboard_3d|psf_randomize_rotation|psf_randomize_size|psf_2d_turbulance, "prt_mesh_dust_1",
     10, 2.0, 10.0, 0.05, 10.0, 39.0,
     (0.2, 0.28), (1.0, 0.0),
     (0.0, 0.94), (1.0, 0.94),
     (0.0, 0.96), (1.0, 0.96),
     (0.0, 0.03), (1.0, 0.03),
     (0.0, 2.0), (1.0, 3.6),
     (1.8, 1.8, 0.3),
     (0.0, 0.0, 1.8),
     0.5,
     130.0,
     0.5,
    ),
    # [WSC] psys_dust_wall: K2 Lime-Sulfur chalky white-tan lime powder impact burst (50% diluted)
    ("avfx_wsc_dust_wall", psf_billboard_3d|psf_global_emit_dir|psf_randomize_rotation|psf_randomize_size, "prtcl_dust_a",
     60, 1.8, 0.3, 0.0, 5.0, 0.5,
     (0.3, 0.36), (1.0, 0.0),
     (0.5, 0.78), (1.0, 0.72),
     (0.5, 0.74), (1.0, 0.66),
     (0.5, 0.52), (1.0, 0.44),
     (0.1, 4.5), (1.0, 10.0),
     (1.4, 1.4, 0.2),
     (0.0, 0.0, 1.4),
     0.6,
     0.0,
     0.0,
    ),
    # [WSC] psys_nurgle_sparks: toxic lime/chlorine floating micro-spores
    ("avfx_wsc_nurgle_sparks", psf_billboard_3d|psf_global_emit_dir|psf_randomize_size, "prt_sparks_mesh_1",
     30, 1.5, 0.2, 0.0, 10.0, 0.02,
     (0.66, 1.0), (1.0, 0.0),
     (1.0, 0.29), (1.0, 0.29),
     (1.0, 0.60), (1.0, 0.60),
     (1.0, 0.0), (1.0, 0.0),
     (0.1, 0.05), (1.0, 0.05),
     (0.8, 0.8, 0.3),
     (0.0, 0.0, 0.9),
     0.3,
     0.0,
     0.0,
    ),
    # [Gothic] psys_dust_blast: crisp white canister pop flash
    ("avfx_gothic_dust_blast", psf_billboard_3d|psf_global_emit_dir|psf_randomize_rotation|psf_randomize_size, "prt_mesh_fire_1",
     50, 0.35, 0.2, 0.03, 10.0, 0.0,
     (0.0, 0.25), (1.0, 0.0),
     (0.0, 1.0), (1.0, 0.8),
     (0.0, 1.0), (1.0, 0.8),
     (0.0, 1.0), (1.0, 0.8),
     (0.0, 0.25), (0.4, 0.75),
     (0.12, 0.12, 0.05),
     (0.0, 0.0, 0.5),
     0.3,
     200.0,
     0.5,
    ),

    # --- B. Trench Shotgun Scavenged Pack (WSC + WotW + Daggerfall; grey -70% smoke) ---
    # [WSC] psys_firearm_flash: intense bright muzzle flash core
    ("avfx_wsc_firearm_flash", psf_billboard_3d|psf_global_emit_dir|psf_randomize_rotation|psf_randomize_size, "prt_mesh_fire_1",
     100, 0.20, 0.2, 0.03, 10.0, 0.0,
     (0.5, 0.8), (1.0, 0.0),
     (0.5, 1.0), (1.0, 0.9),
     (0.5, 0.7), (1.0, 0.3),
     (0.5, 0.2), (1.0, 0.0),
     (0.0, 0.18), (0.4, 0.36),
     (0.04, 0.04, 0.01),
     (0.0, 0.5, 0.0),
     0.0,
     200.0,
     0.5,
    ),
    # [WSC] psys_pistol_flare: forward-shooting fiery shotgun muzzle tongue
    ("avfx_wsc_pistol_flare", psf_billboard_3d, "prt_mesh_fire_1",
     30, 0.20, 0.2, 0.0, 10.0, 0.0,
     (0.0, 1.0), (1.0, 0.0),
     (0.0, 1.0), (0.4, 0.7),
     (0.0, 0.5), (0.4, 0.1),
     (0.0, 0.3), (0.4, 0.2),
     (0.0, 0.4), (1.0, 1.0),
     (0.04, 0.04, 0.01),
     (0.0, 3.0, 0.0),
     0.2,
     200.0,
     0.2,
    ),
    # [WSC] psys_musket_smoke (recolored gunmetal grey + ~70% thinned with burst=9 for trench shotguns)
    ("avfx_wsc_musket_smoke", psf_billboard_3d|psf_randomize_rotation|psf_randomize_size, "prtcl_dust_a",
     90, 3.8, 1.8, -0.002, 90.0, 2.25,
     (0.0, 0.42), (0.85, 0.0),
     (0.0, 0.36), (1.0, 0.24),
     (0.0, 0.36), (1.0, 0.24),
     (0.0, 0.38), (1.0, 0.26),
     (0.0, 2.8), (0.5, 9.0),
     (0.05, 0.05, 0.05),
     (0.0, 4.6, 0.0),
     0.7,
     90.0,
     0.4,
    ),
    # [WSC] psys_pan_smoke: K5 Tear Gas white pressurized jet (50% diluted)
    ("avfx_wsc_pan_smoke", psf_billboard_3d|psf_randomize_rotation|psf_randomize_size, "prtcl_dust_a",
     60, 3.2, 1.8, -0.0003, 90.0, 4.0,
     (0.0, 0.42), (0.78, 0.0),
     (0.0, 0.99), (1.0, 0.99),
     (0.0, 0.99), (1.0, 0.99),
     (0.0, 0.99), (1.0, 0.99),
     (0.0, 1.0), (0.5, 3.75),
     (0.02, 0.02, 0.02),
     (-1.2, 0.5, 0.0),
     0.2,
     0.0,
     0.0,
    ),
    # [WSC] psys_pan_smoke grey shotgun chamber puff (-70% density vs original white pan_smoke)
    ("avfx_wsc_shotgun_pan_smoke", psf_billboard_3d|psf_randomize_rotation|psf_randomize_size, "prtcl_dust_a",
     60, 2.8, 1.8, -0.0003, 90.0, 4.0,
     (0.0, 0.36), (0.72, 0.0),
     (0.0, 0.38), (1.0, 0.26),
     (0.0, 0.38), (1.0, 0.26),
     (0.0, 0.40), (1.0, 0.28),
     (0.0, 0.9), (0.5, 3.2),
     (0.02, 0.02, 0.02),
     (-1.2, 0.5, 0.0),
     0.2,
     0.0,
     0.0,
    ),
    # [WotW] psys_musket_ogon: fiery orange-red shotgun barrel fire (LOD bit stripped)
    ("avfx_wotw_musket_ogon", psf_billboard_3d|psf_randomize_rotation|psf_randomize_size, "prt_mesh_fire_1",
     40, 0.35, 0.7, 0.0, 5.0, 0.5,
     (0.0, 0.65), (0.75, 0.0),
     (0.0, 0.95), (1.0, 0.50),
     (0.0, 0.45), (1.0, 0.20),
     (0.0, 0.10), (1.0, 0.05),
     (0.0, 0.25), (0.3, 0.55),
     (0.1, 0.1, 0.1),
     (0.0, 2.2, 0.0),
     0.15,
     50.0,
     0.2,
    ),
    # [WotW] psys_musket_svet: intense forward golden blast sparks (LOD bit stripped)
    ("avfx_wotw_musket_svet", psf_billboard_3d|psf_randomize_size, "prt_sparks_mesh_1",
     900, 0.28, 0.6, 0.0, 10.0, 0.5,
     (0.0, 0.85), (0.70, 0.0),
     (0.0, 0.90), (1.0, 0.75),
     (0.0, 0.55), (1.0, 0.45),
     (0.0, 0.05), (1.0, 0.0),
     (0.0, 0.45), (1.0, 0.0),
     (0.02, 0.1, 0.1),
     (0.0, 4.5, 0.0),
     0.65,
     0.0,
     0.0,
    ),
    # [Daggerfall] psys_gun_sparks: ferocious roaring buckshot spark cone
    ("avfx_df_gun_sparks", psf_billboard_3d|psf_randomize_size, "prt_sparks_mesh_1",
     200, 0.14, 0.0, 0.0, 0.0, 0.0,
     (0.0, 0.85), (0.7, 0.0),
     (0.0, 1.0), (1.0, 0.6),
     (0.0, 0.55), (1.0, 0.1),
     (0.0, 0.05), (1.0, 0.0),
     (0.0, 0.35), (1.0, 0.05),
     (0.05, 0.05, 0.05),
     (0.0, 8.5, 0.0),
     2.8,
     0.0,
     0.0,
    ),
    # [WSC/WotW] psys_musket_hit_particle: high-velocity buckshot shrapnel/flesh/debris chunks
    ("avfx_wsc_musket_hit_debris", psf_billboard_3d|psf_global_emit_dir|psf_randomize_rotation|psf_randomize_size, "prt_mesh_mud_1",
     2000, 1.4, 0.2, 2.0, 0.0, 0.0,
     (0.0, 1.0), (1.0, 0.2),
     (0.0, 0.12), (1.0, 0.10),
     (0.0, 0.10), (1.0, 0.08),
     (0.0, 0.10), (1.0, 0.08),
     (0.0, 0.125), (0.8, 0.125),
     (0.05, 0.05, 0.05),
     (0.0, 0.0, 6.0),
     3.0,
     100.0,
     0.1,
    ),

    # --- C. Close-Range Shotgun / Heavy Firearm Skull-Crush Gore Pack (FEOD + WotW) ---
    # [FEOD] psys_boom_blood_biubiu: massive omnidirectional crimson gore mist blast
    ("avfx_feod_blood_boom", psf_billboard_3d|psf_global_emit_dir|psf_randomize_rotation|psf_randomize_size, "prt_mesh_blood_3",
     500, 0.65, 0.0, 0.1, 10.0, 0.01,
     (0.0, 0.72), (0.7, 0.45),
     (0.1, 0.85), (1.0, 0.65),
     (0.1, 0.12), (1.0, 0.08),
     (0.1, 0.12), (1.0, 0.08),
     (0.0, 0.45), (1.0, 1.35),
     (0.35, 0.35, 0.35),
     (1.8, 1.2, 1.8),
     6.5,
     0.0,
     0.0,
    ),
    # [WotW] psys_blood_decapitation: violent high-pressure crimson arterial blood burst
    ("avfx_wotw_blood_decap", psf_billboard_3d|psf_global_emit_dir|psf_randomize_rotation|psf_randomize_size, "prt_mesh_blood_3",
     230, 1.6, 0.07, 1.0, 8.0, 11.0,
     (0.0, 0.68), (0.85, 0.0),
     (0.1, 0.45), (1.0, 0.35),
     (0.1, 0.08), (1.0, 0.06),
     (0.1, 0.08), (1.0, 0.06),
     (0.1, 0.22), (1.0, 1.35),
     (0.05, 0.05, 0.05),
     (0.0, 0.0, 3.0),
     0.35,
     300.0,
     0.5,
    ),
    # [WotW] psys_game_blood_4: lingering crimson blood-mist aerosol hanging in air
    ("avfx_wotw_blood_spray", psf_billboard_3d|psf_randomize_rotation|psf_randomize_size, "prt_mesh_blood_3",
     5000, 1.65, 2.75, 0.75, 10.0, 10.0,
     (0.05, 0.26), (0.90, 0.0),
     (0.1, 0.55), (1.0, 0.38),
     (0.1, 0.08), (1.0, 0.06),
     (0.1, 0.08), (1.0, 0.06),
     (0.1, 0.32), (1.0, 0.85),
     (0.08, 0.12, 0.08),
     (0.7, 0.2, 0.9),
     0.85,
     0.0,
     0.0,
    ),
    # === END AVFX SCAVENGED GAS / SHOTGUN / SKULL-CRUSH PARTICLES ===

    # === BEGIN K6 CORPSE CONVERSION FEL-GREEN FLAME & BURST VFX (1815 green flame + Phantasy-style burst) ===
    # 1. Ground persistent green flame (replicates 1815 psys_team_2 pure green prt_mesh_fire_1)
    ("sns_corpse_green_flame", psf_billboard_3d|psf_global_emit_dir|psf_always_emit|psf_randomize_size|psf_randomize_rotation, "prt_mesh_fire_1",
     48, 0.55, 0.2, -0.12, 12.0, 0.0,
     (0.15, 0.95), (1.0, 0.0),
     (0.0, 0.06), (1.0, 0.02),
     (0.0, 1.00), (1.0, 0.72),
     (0.0, 0.18), (1.0, 0.05),
     (0.0, 0.45), (1.0, 0.85),
     (0.16, 0.16, 0.05),
     (0.0, 0.0, 0.55),
     0.12,
     80.0,
     0.0,
    ),
    # 2. High-visibility rising fel-green pillar (visible 40m+ across battlefield on corpse conversion)
    ("sns_corpse_fel_pillar", psf_billboard_3d|psf_global_emit_dir|psf_always_emit|psf_randomize_size|psf_randomize_rotation, "prt_mesh_fire_2",
     120, 1.15, 0.35, -0.45, 18.0, 0.5,
     (0.05, 0.95), (1.0, 0.0),
     (0.0, 0.15), (1.0, 0.04),
     (0.0, 1.00), (1.0, 0.65),
     (0.0, 0.28), (1.0, 0.08),
     (0.0, 1.25), (1.0, 2.85),
     (0.35, 0.35, 0.15),
     (0.0, 0.0, 2.8),
     0.45,
     90.0,
     0.2,
    ),
    # 3. Explosive fel-green sparks burst
    ("sns_corpse_fel_sparks", psf_billboard_3d|psf_global_emit_dir|psf_always_emit|psf_randomize_size, "prt_sparks_mesh_1",
     180, 1.10, 0.45, 0.35, 10.0, 4.0,
     (0.1, 1.0), (1.0, 0.0),
     (0.0, 0.20), (1.0, 0.05),
     (0.0, 1.00), (1.0, 0.80),
     (0.0, 0.25), (1.0, 0.08),
     (0.0, 0.28), (1.0, 0.12),
     (0.25, 0.25, 0.15),
     (0.0, 0.0, 2.4),
     1.8,
     0.0,
     0.0,
    ),
    # 4. Dark sickly green miasma shroud (masks corpse vanish transition)
    ("sns_corpse_fel_miasma", psf_billboard_3d|psf_global_emit_dir|psf_always_emit|psf_randomize_size|psf_randomize_rotation, "prt_mesh_smoke_1",
     90, 1.80, 0.45, -0.18, 20.0, 2.5,
     (0.08, 0.72), (1.0, 0.0),
     (0.0, 0.06), (1.0, 0.03),
     (0.0, 0.48), (1.0, 0.22),
     (0.0, 0.10), (1.0, 0.05),
     (0.0, 0.90), (1.0, 2.40),
     (0.45, 0.45, 0.15),
     (0.0, 0.0, 0.95),
     0.55,
     45.0,
     0.2,
    ),
    # === END K6 CORPSE CONVERSION FEL-GREEN VFX ===

    # === BEGIN 18TH APPENNINICA FIREARM & GRENADE VFX (regular firearms + cowboy grenades only) ===
    ("app_pistol_smoke", psf_billboard_3d|psf_randomize_size, "parti_smoke",
     1000, 4.2, 12.0, -0.01, 60.0, 20.0,
     (0.0, 0.50), (1.0, 0.0),
     (0.0, 0.70), (1.0, 0.40),
     (0.0, 0.80), (1.0, 0.50),
     (0.0, 1.00), (1.0, 0.70),
     (0.0, 5.0), (1.0, 18.0),
     (0.15, 0.10, 0.10),
     (25.0, 25.0, 0.0),
     0.1,
     30.0,
     0.2,
    ),
    ("app_pistol_flash", psf_billboard_3d|psf_randomize_size, "prt_mesh_fire_1",
     1000, 0.08, 2.0, 0.0, 60.0, 1.5,
     (0.5, 0.80), (1.0, 0.50),
     (0.5, 1.00), (1.0, 0.90),
     (0.5, 0.70), (1.0, 0.30),
     (0.5, 0.50), (1.0, 0.30),
     (0.0, 2.0), (0.5, 1.5),
     (0.07, 0.07, 0.07),
     (1.0, 1.0, 0.0),
     0.1,
     0.0,
     0.0,
    ),
    ("app_pistol_pansmoke", psf_billboard_3d|psf_randomize_size, "parti_smoke",
     100, 2.8, 1.0, -0.03, 60.0, 1.5,
     (0.0, 0.75), (1.0, 0.0),
     (0.0, 0.70), (1.0, 0.40),
     (0.0, 0.80), (1.0, 0.50),
     (0.0, 1.00), (1.0, 0.70),
     (0.0, 0.8), (0.9, 8.0),
     (0.01, 0.01, 0.01),
     (0.0, 0.0, 0.5),
     0.1,
     0.0,
     0.0,
    ),
    ("app_pistol_panflash", psf_billboard_3d|psf_randomize_size, "prt_mesh_fire_1",
     1000, 0.08, 2.0, 0.0, 60.0, 1.5,
     (0.5, 0.80), (1.0, 0.50),
     (0.5, 1.00), (1.0, 0.90),
     (0.5, 0.70), (1.0, 0.30),
     (0.5, 0.40), (1.0, 0.20),
     (0.0, 2.0), (1.0, 1.5),
     (0.05, 0.05, 0.07),
     (0.0, 0.0, 0.0),
     0.1,
     0.0,
     0.0,
    ),
    ("app_musket_smoke", psf_billboard_3d, "prtcl_dust_a",
     80, 4.5, 20.0, 0.0, 3.0, 80.0,
     (0.0, 0.90), (0.75, 0.50),
     (0.0, 0.90), (1.0, 0.90),
     (0.0, 0.95), (1.0, 0.95),
     (0.0, 1.00), (1.0, 1.00),
     (0.0, 5.0), (1.0, 14.0),
     (0.0, 0.5, 0.0),
     (0.0, 50.0, 0.0),
     0.5,
     50.0,
     0.3,
    ),
    ("app_musket_longsmoke", psf_billboard_3d|psf_randomize_size, "parti_smoke",
     1000, 6.8, 21.0, -1.1, 20.0, 60.0,
     (0.0, 0.95), (1.0, 0.0),
     (0.0, 0.80), (0.02, 0.80),
     (0.0, 0.50), (0.02, 0.90),
     (0.0, 0.30), (0.02, 1.00),
     (0.0, 12.0), (1.0, 85.0),
     (0.15, 0.10, 0.10),
     (0.0, 80.0, 0.0),
     0.1,
     50.0,
     0.2,
    ),
    ("app_musket_flash", 0, "parti_muzzleblast",
     1000, 0.12, 17.0, 0.0, 20.0, 1.5,
     (0.5, 1.00), (1.0, 0.0),
     (0.5, 1.00), (1.0, 1.00),
     (0.5, 0.70), (1.0, 0.70),
     (0.5, 0.60), (1.0, 0.60),
     (0.0, 2.0), (0.5, 1.5),
     (0.07, 0.07, 0.07),
     (0.0, 25.0, 0.0),
     1.0,
     0.0,
     0.0,
    ),
    ("app_musket_pansmoke", psf_billboard_3d|psf_randomize_size, "parti_smoke",
     100, 2.8, 17.0, -0.05, 60.0, 20.0,
     (0.0, 0.75), (1.0, 0.0),
     (0.0, 0.70), (1.0, 0.40),
     (0.0, 0.80), (1.0, 0.50),
     (0.0, 1.00), (1.0, 0.70),
     (0.0, 4.0), (0.9, 8.0),
     (0.01, 0.01, 0.01),
     (20.0, 2.0, 15.0),
     0.1,
     25.0,
     0.5,
    ),
    ("app_bullet_dirt", psf_billboard_3d|psf_global_emit_dir|psf_randomize_size|psf_randomize_rotation, "parti_dirt",
     1000, 3.0, 8.0, 4.0, 25.0, 70.0,
     (0.0, 1.0), (1.0, 1.0),
     (0.0, 0.8), (0.02, 0.8),
     (0.0, 0.9), (0.02, 0.9),
     (0.0, 1.0), (0.02, 1.0),
     (0.0, 6.0), (1.0, 3.0),
     (0.01, 0.01, 0.01),
     (0.0, 0.0, 15.0),
     3.0,
     50.0,
     0.5,
    ),
    ("app_bullet_dust", psf_billboard_3d|psf_global_emit_dir|psf_randomize_size|psf_randomize_rotation, "parti_smoke",
     1000, 3.0, 8.0, 0.0, 25.0, 70.0,
     (0.0, 1.0), (1.0, 0.0),
     (0.0, 1.0), (0.02, 1.0),
     (0.0, 0.7), (0.02, 0.7),
     (0.0, 0.4), (0.02, 0.4),
     (0.0, 6.0), (1.0, 3.0),
     (0.01, 0.01, 0.01),
     (0.0, 0.0, 15.0),
     3.0,
     50.0,
     0.5,
    ),
    ("app_bullet_dirtsplosion", psf_billboard_3d|psf_global_emit_dir|psf_randomize_rotation, "parti_dirtsplosion",
     1000, 1.0, 5.0, 0.0, 25.0, 0.0,
     (0.0, 1.0), (1.0, 0.0),
     (0.0, 1.0), (0.02, 1.0),
     (0.0, 1.0), (0.02, 1.0),
     (0.0, 1.0), (0.02, 1.0),
     (0.0, 5.0), (1.0, 14.0),
     (0.0, 0.0, 0.0),
     (0.0, 0.0, 5.0),
     0.0,
     0.0,
     0.0,
    ),
    ("app_shell_smoke", psf_billboard_3d|psf_randomize_size, "parti_smoke",
     1000, 5.0, 8.0, -0.05, 20.0, 70.0,
     (0.0, 0.30), (1.0, 0.0),
     (0.0, 0.80), (0.02, 0.80),
     (0.0, 0.90), (0.02, 0.90),
     (0.0, 1.00), (0.02, 1.00),
     (0.0, 25.0), (1.0, 35.0),
     (0.15, 0.10, 0.10),
     (0.0, 0.0, 40.0),
     1.0,
     50.0,
     0.2,
    ),
    ("app_shell_longsmoke", psf_billboard_3d|psf_randomize_size, "parti_smoke",
     1000, 11.0, 8.0, -1.0, 20.0, 70.0,
     (0.0, 0.50), (1.0, 0.0),
     (0.0, 0.80), (0.02, 0.80),
     (0.0, 0.50), (0.02, 0.90),
     (0.0, 0.30), (0.02, 1.00),
     (0.0, 25.0), (1.0, 80.0),
     (0.15, 0.10, 0.10),
     (0.0, 0.0, 40.0),
     0.1,
     50.0,
     0.2,
    ),
    ("app_shell_flash", psf_billboard_3d|psf_randomize_size, "prt_mesh_fire_1",
     1000, 0.25, 2.0, 0.0, 60.0, 1.5,
     (0.5, 0.80), (1.0, 0.50),
     (0.5, 1.00), (1.0, 0.90),
     (0.5, 0.50), (1.0, 0.30),
     (0.5, 0.40), (1.0, 0.30),
     (0.0, 15.0), (0.5, 6.0),
     (0.07, 0.07, 0.07),
     (0.0, 0.0, 5.0),
     0.1,
     0.0,
     0.0,
    ),
    ("app_shell_rockets", psf_billboard_3d|psf_global_emit_dir|psf_randomize_size|psf_randomize_rotation, "parti_sparks",
     1000, 1.0, 8.0, 4.0, 25.0, 70.0,
     (0.0, 1.0), (1.0, 1.0),
     (0.0, 0.8), (0.02, 0.8),
     (0.0, 0.9), (0.02, 0.9),
     (0.0, 1.0), (0.02, 1.0),
     (0.0, 5.0), (1.0, 8.0),
     (0.01, 0.01, 0.01),
     (0.0, 0.0, 35.0),
     15.0,
     50.0,
     0.2,
    ),
    ("app_shell_dirtsplosion", psf_billboard_3d|psf_global_emit_dir, "parti_dirtsplosion_big",
     1000, 0.8, 5.0, 0.0, 25.0, 0.0,
     (0.0, 1.0), (1.0, 0.0),
     (0.0, 1.0), (0.02, 1.0),
     (0.0, 1.0), (0.02, 1.0),
     (0.0, 1.0), (0.02, 1.0),
     (0.0, 12.0), (1.0, 60.0),
     (0.0, 0.0, 0.0),
     (0.0, 0.0, 5.0),
     0.0,
     0.0,
     0.0,
    ),
    # === END 18TH APPENNINICA FIREARM & GRENADE VFX ===

    # === BEGIN ACADEMY T4 SONIC ORB 35-DEG INVERTED-CONE LIGHT-BLUE WAVE VFX ===
    # Rising horizontal concentric rings tracing an exact 35-deg inverted cone:
    # vz=2.65 m/s * life=1.05s => dz=2.78m; diameter 0.35m -> 4.25m => dr=1.95m; atan(1.95/2.78) = 35.0 deg!
    ("arkham_sonic_orb_ring", psf_global_emit_dir|psf_always_emit, "prt_arkham_sonic_ring_flat",
     6, 1.05, 0.0, 0.0, 0.0, 0.0,
     (0.0, 0.88), (1.0, 0.0),
     (0.0, 0.62), (1.0, 0.45),
     (0.0, 0.84), (1.0, 0.76),
     (0.0, 1.00), (1.0, 1.00),
     (0.0, 0.35), (1.0, 4.25),
     (0.03, 0.03, 0.02),
     (0.0, 0.0, 2.65),
     0.0,
     16.0,
     0.0,
    ),
    # 3D hollow 35-deg inverted cone wave shell expanding smoothly outward from ground/wall attachment apex
    ("arkham_sonic_orb_pulse", psf_global_emit_dir|psf_always_emit, "prt_arkham_sonic_cone_35",
     4, 0.95, 0.0, 0.0, 0.0, 0.0,
     (0.0, 0.62), (1.0, 0.0),
     (0.0, 0.60), (1.0, 0.44),
     (0.0, 0.83), (1.0, 0.75),
     (0.0, 1.00), (1.0, 1.00),
     (0.0, 0.38), (1.0, 3.40),
     (0.02, 0.02, 0.01),
     (0.0, 0.0, 0.08),
     0.0,
     22.0,
     0.0,
    ),
    # Light-blue acoustic resonance sparks radiating upward inside the 35-deg inverted cone
    ("arkham_sonic_orb_core", psf_billboard_2d|psf_global_emit_dir|psf_always_emit, "prt_arkham_sonic_core",
     12, 0.68, 0.15, 0.0, 0.0, 0.0,
     (0.0, 0.82), (1.0, 0.0),
     (0.0, 0.66), (1.0, 0.48),
     (0.0, 0.86), (1.0, 0.78),
     (0.0, 1.00), (1.0, 1.00),
     (0.0, 0.18), (1.0, 0.65),
     (0.06, 0.06, 0.02),
     (0.0, 0.0, 2.50),
     0.68,
     55.0,
     0.18,
    ),
    ("arkham_sonic_orb_hit", psf_billboard_2d|psf_always_emit, "prt_arkham_sonic_core",
     16, 0.36, 0.4, 0.0, 0.0, 0.0,
     (0.0, 0.78), (1.0, 0.0),
     (0.0, 0.64), (1.0, 0.46),
     (0.0, 0.85), (1.0, 0.76),
     (0.0, 1.00), (1.0, 1.00),
     (0.0, 0.22), (1.0, 1.10),
     (0.16, 0.16, 0.20),
     (0.0, 0.0, 0.35),
     0.25,
     85.0,
     0.2,
    ),
    # === END ACADEMY T4 SONIC ORB 35-DEG INVERTED-CONE LIGHT-BLUE WAVE VFX ===

    # === BEGIN K1 T5 STEAM-PISTON POLEHAMMER HIGH-PRESSURE SCALDING STEAM JET VFX ===
    # Nozzle jet flash using Roverside Share_prt_sfs_smoke_3 + Share_particles_sfs.dds
    ("k1_steam_jet_nozzle", psf_billboard_3d|psf_randomize_size|psf_randomize_rotation, "Share_prt_sfs_smoke_3",
     90, 0.42, 3.2, -0.15, 25.0, 12.0,
     (0.0, 0.85), (1.0, 0.0),
     (0.0, 0.96), (1.0, 0.85),
     (0.0, 0.99), (1.0, 0.92),
     (0.0, 1.00), (1.0, 0.98),
     (0.0, 0.22), (0.85, 1.18),
     (0.02, 0.02, 0.02),
     (0.0, 13.5, 0.0),
     0.10,
     220.0,
     1.5,
    ),
    # High-velocity pressurized scalding steam jet column (L&D flame_jet / BW flamer_fire kinematics: vy=26.0, rand=0.12, damping=4.6)
    ("k1_steam_jet_stream", psf_billboard_3d|psf_randomize_size|psf_randomize_rotation, "Share_prt_sfs_smoke_3",
     120, 0.78, 4.6, -0.35, 18.0, 16.0,
     (0.05, 0.78), (1.0, 0.0),
     (0.0, 0.94), (0.6, 0.82),
     (0.0, 0.98), (0.6, 0.90),
     (0.0, 1.00), (0.6, 0.96),
     (0.0, 0.28), (0.85, 2.15),
     (0.03, 0.03, 0.03),
     (0.0, 26.0, 0.0),
     0.12,
     260.0,
     2.2,
    ),
    # Secondary billowing white-cyan scalding mist trail using prt_mesh_steam_1
    ("k1_steam_jet_mist", psf_billboard_3d|psf_randomize_size|psf_randomize_rotation, "prt_mesh_steam_1",
     80, 0.92, 4.2, -0.45, 22.0, 14.0,
     (0.08, 0.65), (1.0, 0.0),
     (0.0, 0.90), (0.7, 0.78),
     (0.0, 0.96), (0.7, 0.88),
     (0.0, 1.00), (0.7, 0.95),
     (0.0, 0.36), (0.90, 2.35),
     (0.04, 0.04, 0.04),
     (0.0, 21.0, 0.0),
     0.15,
     180.0,
     2.0,
    ),
    # === END K1 T5 STEAM-PISTON POLEHAMMER HIGH-PRESSURE SCALDING STEAM JET VFX ===

    # === BEGIN WANQING CONSTANT PILOT FLAME + VASNAR TOXIC BREATH + IND_CHILE_5 GALLOP DUST ===
    # Constant live muzzle pilot flame (ported from 晚清余晖：物竞与天择 psys_pistol_flare / psys_torch_fire, psf_always_emit)
    ("k1_hammer_pilot_flame", psf_billboard_3d|psf_always_emit|psf_randomize_size|psf_randomize_rotation, "prt_mesh_fire_1",
     42, 0.28, 0.25, -0.05, 10.0, 0.0,
     (0.0, 0.95), (1.0, 0.0),
     (0.0, 1.00), (0.5, 0.85),
     (0.0, 0.62), (0.5, 0.22),
     (0.0, 0.24), (0.5, 0.06),
     (0.0, 0.16), (0.7, 0.36),
     (0.03, 0.03, 0.02),
     (0.0, 0.65, 0.22),
     0.15,
     180.0,
     0.35,
    ),
    # Constant live nozzle sparks (ported from 晚清余晖：物竞与天择 psys_flash_pan, psf_always_emit)
    ("k1_hammer_pilot_sparks", psf_billboard_3d|psf_always_emit|psf_randomize_size, "prt_sparks_mesh_1",
     26, 0.24, 0.20, 0.03, 25.0, 1.5,
     (0.2, 0.85), (1.0, 0.0),
     (0.0, 1.00), (1.0, 0.90),
     (0.0, 0.68), (1.0, 0.28),
     (0.0, 0.22), (1.0, 0.05),
     (0.0, 0.10), (0.6, 0.22),
     (0.03, 0.03, 0.02),
     (0.0, 0.90, 0.15),
     0.20,
     150.0,
     0.10,
    ),
    # Exact World of Vasnar psys_toxic_breath_1 (dense wide pressurized toxic-steam cloud: 1800, vel=(0,8,0), rand=0.8)
    ("k1_vas_toxic_breath_1", psf_billboard_3d|psf_randomize_size|psf_randomize_rotation, "prt_mesh_mud_1",
     1800, 3.80, 3.80, 0.0, 0.0, 0.0,
     (0.0, 0.50), (0.80, 0.0),
     (0.0, 0.01), (0.10, 0.01),
     (0.0, 0.06), (0.10, 0.01),
     (0.0, 0.03), (0.10, 0.01),
     (0.10, 0.038), (0.30, 0.18),
     (0.0, 0.0, 0.0),
     (0.0, 8.0, 0.0),
     0.80,
     800.0,
     2.8,
    ),
    # Exact World of Vasnar psys_toxic_breath_2 (bright green-yellow toxic vapor plume: 800, vel=(0,8,0), rand=0.8)
    ("k1_vas_toxic_breath_2", psf_billboard_3d|psf_randomize_size|psf_randomize_rotation, "prtcl_splash_b",
     800, 2.80, 3.80, 0.0, 0.0, 0.0,
     (0.0, 0.80), (0.80, 0.0),
     (0.0, 0.65), (0.50, 0.45),
     (0.0, 0.90), (0.50, 0.90),
     (0.0, 0.30), (0.50, 0.30),
     (0.10, 0.10), (0.20, 1.00),
     (0.0, 0.0, 0.0),
     (0.0, 8.0, 0.0),
     0.80,
     800.0,
     1.8,
    ),
    # Exact World of Vasnar psys_plague_1 (target hit / lingering toxic affliction body mist)
    ("k1_vas_plague_hit_1", psf_billboard_3d|psf_randomize_size|psf_randomize_rotation, "prt_mesh_mud_1",
     666, 0.80, 0.50, -0.09, 8.0, 6.0,
     (0.0, 0.30), (0.80, 0.0),
     (0.0, 0.01), (0.10, 0.01),
     (0.0, 0.06), (0.10, 0.01),
     (0.0, 0.03), (0.10, 0.01),
     (0.40, 0.10), (1.0, 0.08),
     (0.16, 0.16, 0.16),
     (0.0, 0.0, 0.0),
     0.0,
     66.0,
     0.8,
    ),
    # Exact World of Vasnar psys_plague_2 (target hit / lingering toxic droplets across torso/head)
    ("k1_vas_plague_hit_2", psf_billboard_3d|psf_randomize_size|psf_randomize_rotation, "prtcl_splash_b",
     15, 0.60, 0.50, -0.07, 8.0, 1.0,
     (0.0, 0.50), (0.80, 0.0),
     (0.0, 0.65), (0.50, 0.45),
     (0.0, 0.90), (0.50, 0.90),
     (0.0, 0.30), (0.50, 0.30),
     (0.0, 0.20), (1.0, 0.30),
     (0.18, 0.18, 0.18),
     (0.0, 0.0, 0.0),
     0.0,
     188.0,
     0.8,
    ),
    # IND_CHILE_5 heavy cavalry full-gallop dust cloud (ported from IND_CHILE_5 psys_game_hoof_dust)
    ("k1_brunton_gallop_dust", psf_billboard_3d|psf_global_emit_dir|psf_randomize_size|psf_randomize_rotation, "prt_mesh_dust_1",
     14, 3.00, 10.0, 0.02, 12.0, 39.0,
     (0.10, 0.58), (1.0, 0.0),
     (0.0, 0.24), (1.0, 0.24),
     (0.0, 0.18), (1.0, 0.18),
     (0.0, 0.09), (1.0, 0.09),
     (0.0, 2.60), (1.0, 9.80),
     (0.60, 0.80, 0.85),
     (0.0, 0.0, 3.60),
     0.80,
     130.0,
     0.50,
    ),
    # === END WANQING CONSTANT PILOT FLAME + VASNAR TOXIC BREATH + IND_CHILE_5 GALLOP DUST ===
]
