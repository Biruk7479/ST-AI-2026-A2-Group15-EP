```json
{
 "datasets": [
  "iris",
  "wine",
  "seeds",
  "blobs_convex",
  "blobs_hard",
  "blobs_mild",
  "circles",
  "circles_noisy",
  "moons",
  "moons_noisy",
  "spirals",
  "breast_cancer",
  "banknote",
  "digits",
  "pendigits"
 ],
 "n_records": 9930,
 "ari_free": {
  "cmp": {
   "sdps": {
    "banknote": "+",
    "pendigits": "+",
    "digits": "+",
    "breast_cancer": "=",
    "seeds": "=",
    "spirals": "=",
    "moons_noisy": "=",
    "wine": "=",
    "circles_noisy": "=",
    "iris": "=",
    "blobs_convex": "=",
    "blobs_hard": "=",
    "blobs_mild": "=",
    "circles": "=",
    "moons": "="
   },
   "random_search": {
    "digits": "+",
    "banknote": "+",
    "pendigits": "+",
    "spirals": "=",
    "breast_cancer": "-",
    "seeds": "=",
    "circles_noisy": "=",
    "moons_noisy": "=",
    "wine": "=",
    "iris": "=",
    "blobs_convex": "=",
    "blobs_hard": "=",
    "blobs_mild": "=",
    "circles": "=",
    "moons": "="
   },
   "dynmsc_geo": {
    "circles_noisy": "+",
    "seeds": "+",
    "blobs_hard": "-",
    "breast_cancer": "+",
    "wine": "+",
    "pendigits": "+",
    "banknote": "+",
    "digits": "+",
    "moons_noisy": "+",
    "spirals": "+",
    "iris": "=",
    "blobs_convex": "=",
    "blobs_mild": "=",
    "circles": "=",
    "moons": "="
   },
   "kmeanspp_ksel": {
    "circles_noisy": "+",
    "seeds": "+",
    "blobs_hard": "-",
    "wine": "-",
    "banknote": "+",
    "breast_cancer": "-",
    "moons_noisy": "+",
    "moons": "+",
    "circles": "+",
    "spirals": "+",
    "pendigits": "=",
    "digits": "=",
    "iris": "=",
    "blobs_convex": "=",
    "blobs_mild": "="
   },
   "woa_ksel": {
    "circles": "+",
    "circles_noisy": "+",
    "moons": "+",
    "spirals": "+",
    "blobs_hard": "-",
    "banknote": "+",
    "breast_cancer": "-",
    "moons_noisy": "+",
    "wine": "-",
    "seeds": "+",
    "pendigits": "=",
    "digits": "=",
    "iris": "=",
    "blobs_convex": "=",
    "blobs_mild": "="
   },
   "dynmsc_euclid": {
    "circles_noisy": "+",
    "seeds": "+",
    "blobs_hard": "-",
    "breast_cancer": "+",
    "wine": "+",
    "moons": "+",
    "spirals": "+",
    "pendigits": "+",
    "circles": "+",
    "digits": "+",
    "moons_noisy": "+",
    "banknote": "+",
    "iris": "=",
    "blobs_convex": "=",
    "blobs_mild": "="
   },
   "dbscan": {
    "iris": "+",
    "seeds": "+",
    "blobs_convex": "+",
    "blobs_hard": "-",
    "blobs_mild": "+",
    "circles": "+",
    "moons": "+",
    "breast_cancer": "+",
    "wine": "+",
    "moons_noisy": "-",
    "spirals": "+",
    "pendigits": "+",
    "banknote": "-",
    "circles_noisy": "-",
    "digits": "+"
   },
   "hdbscan": {
    "iris": "+",
    "seeds": "+",
    "blobs_hard": "-",
    "breast_cancer": "+",
    "wine": "+",
    "moons_noisy": "+",
    "spirals": "+",
    "circles_noisy": "-",
    "digits": "+",
    "pendigits": "=",
    "banknote": "=",
    "blobs_convex": "=",
    "blobs_mild": "=",
    "circles": "=",
    "moons": "="
   }
  },
  "medians": {
   "iris": {
    "dmep": 0.5681159420289855,
    "sdps": 0.5681159420289855,
    "random_search": 0.5681159420289855,
    "dynmsc_geo": 0.5681159420289855,
    "kmeanspp_ksel": 0.5681159420289855,
    "woa_ksel": 0.5681159420289855,
    "dynmsc_euclid": 0.5681159420289855,
    "dbscan": 0.5437620604567994,
    "hdbscan": 0.5637510205230709
   },
   "wine": {
    "dmep": 0.45356971295105997,
    "sdps": 0.45356971295105997,
    "random_search": 0.45356971295105997,
    "dynmsc_geo": 0.4463801265286848,
    "kmeanspp_ksel": 0.8974949815093207,
    "woa_ksel": 0.7766766964897591,
    "dynmsc_euclid": -0.005248167640347208,
    "dbscan": -0.007081180347391132,
    "hdbscan": 0.3422308155663096
   },
   "seeds": {
    "dmep": 0.4807357796386379,
    "sdps": 0.4807357796386379,
    "random_search": 0.4762028192720387,
    "dynmsc_geo": 0.46488234966056063,
    "kmeanspp_ksel": 0.4805275822119241,
    "woa_ksel": 0.47572160176153466,
    "dynmsc_euclid": 0.38160661331918133,
    "dbscan": 0.00018404319230804625,
    "hdbscan": 0.21027697766108724
   },
   "blobs_convex": {
    "dmep": 1.0,
    "sdps": 1.0,
    "random_search": 1.0,
    "dynmsc_geo": 1.0,
    "kmeanspp_ksel": 1.0,
    "woa_ksel": 1.0,
    "dynmsc_euclid": 1.0,
    "dbscan": 0.8829595542621195,
    "hdbscan": 1.0
   },
   "blobs_hard": {
    "dmep": 0.8198881068399206,
    "sdps": 0.8198881068399206,
    "random_search": 0.8198881068399206,
    "dynmsc_geo": 1.0,
    "kmeanspp_ksel": 0.9954750105416839,
    "woa_ksel": 1.0,
    "dynmsc_euclid": 1.0,
    "dbscan": 0.9684007534030868,
    "hdbscan": 1.0
   },
   "blobs_mild": {
    "dmep": 1.0,
    "sdps": 1.0,
    "random_search": 1.0,
    "dynmsc_geo": 1.0,
    "kmeanspp_ksel": 1.0,
    "woa_ksel": 1.0,
    "dynmsc_euclid": 1.0,
    "dbscan": 0.9423056939230419,
    "hdbscan": 1.0
   },
   "circles": {
    "dmep": 1.0,
    "sdps": 1.0,
    "random_search": 1.0,
    "dynmsc_geo": 1.0,
    "kmeanspp_ksel": 0.11283478539484765,
    "woa_ksel": 0.1169642675841342,
    "dynmsc_euclid": 0.10483029138994185,
    "dbscan": 0.5501661946645794,
    "hdbscan": 1.0
   },
   "circles_noisy": {
    "dmep": 0.18315877067270067,
    "sdps": 0.183260477680101,
    "random_search": 0.23675339636211976,
    "dynmsc_geo": 0.15629662492123503,
    "kmeanspp_ksel": 0.11491833041627483,
    "woa_ksel": 0.1111102547513393,
    "dynmsc_euclid": 0.11203312992295571,
    "dbscan": 0.5962414757671303,
    "hdbscan": 0.5856746438764394
   },
   "moons": {
    "dmep": 1.0,
    "sdps": 1.0,
    "random_search": 1.0,
    "dynmsc_geo": 1.0,
    "kmeanspp_ksel": 0.18483156963705705,
    "woa_ksel": 0.23554101539356137,
    "dynmsc_euclid": 0.18439728636705488,
    "dbscan": 0.4106078543159907,
    "hdbscan": 1.0
   },
   "moons_noisy": {
    "dmep": 0.6521723485488611,
    "sdps": 0.6521723485488611,
    "random_search": 0.665187717359956,
    "dynmsc_geo": 0.6392837838567228,
    "kmeanspp_ksel": 0.461320758839128,
    "woa_ksel": 0.47228815329107376,
    "dynmsc_euclid": 0.4722870681980898,
    "dbscan": 0.8688584194671055,
    "hdbscan": 0.06414934441525073
   },
   "spirals": {
    "dmep": 0.7050239987663285,
    "sdps": 0.7050239987663285,
    "random_search": 0.7050239987663285,
    "dynmsc_geo": 0.21067786598200217,
    "kmeanspp_ksel": 0.09113758079162862,
    "woa_ksel": 0.09547096776745188,
    "dynmsc_euclid": 0.09182947487309111,
    "dbscan": 0.15696384350408968,
    "hdbscan": 0.18835562877310785
   },
   "breast_cancer": {
    "dmep": 0.16148655277969937,
    "sdps": 0.16148655277969937,
    "random_search": 0.2441440485787622,
    "dynmsc_geo": 0.0048283446965917305,
    "kmeanspp_ksel": 0.6536246043910179,
    "woa_ksel": 0.6559139977825212,
    "dynmsc_euclid": 0.0072761828173037914,
    "dbscan": 0.014965939759133032,
    "hdbscan": 0.15598711616690192
   },
   "banknote": {
    "dmep": 0.23035879699228956,
    "sdps": -0.0032073587436602454,
    "random_search": -0.0032073587436602454,
    "dynmsc_geo": -0.0032073587436602454,
    "kmeanspp_ksel": 0.10062270067872801,
    "woa_ksel": 0.05754788216817153,
    "dynmsc_euclid": 0.05032487701507679,
    "dbscan": 0.7188352236761609,
    "hdbscan": 0.29828669783845496
   },
   "digits": {
    "dmep": 0.6419368653595914,
    "sdps": 0.0041982256003637915,
    "random_search": 0.008787648489163864,
    "dynmsc_geo": 3.7720607448890294e-06,
    "kmeanspp_ksel": 0.6067829065272772,
    "woa_ksel": 0.4679656824577568,
    "dynmsc_euclid": -1.73882800191226e-06,
    "dbscan": 9.990508588026831e-05,
    "hdbscan": 0.10568199171092738
   },
   "pendigits": {
    "dmep": 0.35886258153454326,
    "sdps": 0.10682038982865168,
    "random_search": 0.1074105009306865,
    "dynmsc_geo": 5.908836656416166e-05,
    "kmeanspp_ksel": 0.446406833257438,
    "woa_ksel": 0.4235063711447005,
    "dynmsc_euclid": 0.0019383344385167024,
    "dbscan": 0.0006069414623298622,
    "hdbscan": 0.26214967889238583
   }
  },
  "ranks": {
   "dmep": 3.6333333333333333,
   "sdps": 4.433333333333334,
   "random_search": 4.2,
   "dynmsc_geo": 5.5,
   "kmeanspp_ksel": 4.733333333333333,
   "woa_ksel": 4.633333333333334,
   "dynmsc_euclid": 6.766666666666667,
   "dbscan": 6.266666666666667,
   "hdbscan": 4.833333333333333
  },
  "friedman_p": 0.013820572656170661,
  "nemenyi_cd": 3.102,
  "beyond_cd_of_ref": [
   "dynmsc_euclid"
  ],
  "complete": [
   "iris",
   "wine",
   "seeds",
   "blobs_convex",
   "blobs_hard",
   "blobs_mild",
   "circles",
   "circles_noisy",
   "moons",
   "moons_noisy",
   "spirals",
   "breast_cancer",
   "banknote",
   "digits",
   "pendigits"
  ]
 },
 "ari_truek": {
  "cmp": {
   "kmeanspp_true_k": {
    "moons": "+",
    "spirals": "+",
    "digits": "+",
    "iris": "-",
    "blobs_hard": "-",
    "breast_cancer": "-",
    "wine": "-",
    "moons_noisy": "+",
    "circles": "+",
    "circles_noisy": "+",
    "seeds": "+",
    "pendigits": "=",
    "banknote": "=",
    "blobs_convex": "=",
    "blobs_mild": "="
   },
   "fasterpam_true_k": {
    "moons_noisy": "+",
    "spirals": "+",
    "breast_cancer": "-",
    "blobs_hard": "-",
    "iris": "-",
    "moons": "+",
    "circles": "+",
    "circles_noisy": "+",
    "wine": "-",
    "seeds": "+",
    "digits": "=",
    "pendigits": "=",
    "banknote": "=",
    "blobs_convex": "=",
    "blobs_mild": "="
   },
   "dpc_true_k": {
    "digits": "+",
    "iris": "+",
    "circles": "+",
    "moons_noisy": "-",
    "spirals": "+",
    "breast_cancer": "+",
    "seeds": "-",
    "blobs_hard": "-",
    "circles_noisy": "+",
    "banknote": "-",
    "pendigits": "=",
    "wine": "=",
    "blobs_convex": "=",
    "blobs_mild": "=",
    "moons": "="
   },
   "woa_true_k": {
    "digits": "+",
    "pendigits": "+",
    "wine": "-",
    "blobs_hard": "-",
    "iris": "-",
    "circles": "+",
    "spirals": "+",
    "moons": "+",
    "breast_cancer": "-",
    "circles_noisy": "+",
    "moons_noisy": "+",
    "seeds": "=",
    "banknote": "=",
    "blobs_convex": "=",
    "blobs_mild": "="
   },
   "spectral_true_k": {
    "pendigits": "-",
    "iris": "+",
    "moons_noisy": "+",
    "spirals": "+",
    "breast_cancer": "-",
    "blobs_hard": "-",
    "wine": "-",
    "circles_noisy": "-",
    "banknote": "=",
    "seeds": "=",
    "digits": "=",
    "blobs_convex": "=",
    "blobs_mild": "=",
    "circles": "=",
    "moons": "="
   }
  },
  "medians": {
   "iris": {
    "dmep_true_k": 0.5149369402475278,
    "kmeanspp_true_k": 0.6201351808870379,
    "fasterpam_true_k": 0.676454462051257,
    "dpc_true_k": 0.45666038938324494,
    "woa_true_k": 0.6575298575445199,
    "spectral_true_k": 0.47570034457913085
   },
   "wine": {
    "dmep_true_k": 0.41682220292523986,
    "kmeanspp_true_k": 0.8974949815093207,
    "fasterpam_true_k": 0.7411365432162113,
    "dpc_true_k": 0.4988560555913192,
    "woa_true_k": 0.7695975678036908,
    "spectral_true_k": 0.8803997758776985
   },
   "seeds": {
    "dmep_true_k": 0.7740861281941707,
    "kmeanspp_true_k": 0.7732937360806309,
    "fasterpam_true_k": 0.7469560627103476,
    "dpc_true_k": 0.7997462005203086,
    "woa_true_k": 0.725439425548134,
    "spectral_true_k": 0.7690082943406361
   },
   "blobs_convex": {
    "dmep_true_k": 1.0,
    "kmeanspp_true_k": 1.0,
    "fasterpam_true_k": 1.0,
    "dpc_true_k": 1.0,
    "woa_true_k": 1.0,
    "spectral_true_k": 1.0
   },
   "blobs_hard": {
    "dmep_true_k": 0.7740464462493084,
    "kmeanspp_true_k": 0.9954750105416839,
    "fasterpam_true_k": 0.9954750105416839,
    "dpc_true_k": 1.0,
    "woa_true_k": 0.9954750105416839,
    "spectral_true_k": 1.0
   },
   "blobs_mild": {
    "dmep_true_k": 1.0,
    "kmeanspp_true_k": 1.0,
    "fasterpam_true_k": 1.0,
    "dpc_true_k": 1.0,
    "woa_true_k": 1.0,
    "spectral_true_k": 1.0
   },
   "circles": {
    "dmep_true_k": 1.0,
    "kmeanspp_true_k": -0.001991710267457272,
    "fasterpam_true_k": -0.001991710267457272,
    "dpc_true_k": 0.004404947225067023,
    "woa_true_k": -0.0019904225692945897,
    "spectral_true_k": 1.0
   },
   "circles_noisy": {
    "dmep_true_k": 0.17867614366216936,
    "kmeanspp_true_k": -0.0020075170403125253,
    "fasterpam_true_k": -0.001943774850599216,
    "dpc_true_k": 0.030531813433444056,
    "woa_true_k": -0.0019374654653126593,
    "spectral_true_k": 0.39333648298019935
   },
   "moons": {
    "dmep_true_k": 1.0,
    "kmeanspp_true_k": 0.47781796159199874,
    "fasterpam_true_k": 0.520340252152838,
    "dpc_true_k": 1.0,
    "woa_true_k": 0.5002833456198394,
    "spectral_true_k": 1.0
   },
   "moons_noisy": {
    "dmep_true_k": 0.6521723485488611,
    "kmeanspp_true_k": 0.461320758839128,
    "fasterpam_true_k": 0.5002625381441754,
    "dpc_true_k": 0.6521848194149056,
    "woa_true_k": 0.4974333443805842,
    "spectral_true_k": 0.5706906511768953
   },
   "spirals": {
    "dmep_true_k": 0.7050239987663285,
    "kmeanspp_true_k": 0.026272642570281123,
    "fasterpam_true_k": 0.024953284879169754,
    "dpc_true_k": 0.01346885935067291,
    "woa_true_k": 0.02561452794035435,
    "spectral_true_k": 0.5175088901666887
   },
   "breast_cancer": {
    "dmep_true_k": 0.16148655277969937,
    "kmeanspp_true_k": 0.6536246043910179,
    "fasterpam_true_k": 0.607897053014855,
    "dpc_true_k": 0.01888864268992229,
    "woa_true_k": 0.6456171797615049,
    "spectral_true_k": 0.7246906886068718
   },
   "banknote": {
    "dmep_true_k": 0.007960571642203255,
    "kmeanspp_true_k": 0.012876881069629309,
    "fasterpam_true_k": 0.010537801624703047,
    "dpc_true_k": 0.9199711365066935,
    "woa_true_k": 0.024962881964950785,
    "spectral_true_k": 9.273016246362316e-05
   },
   "digits": {
    "dmep_true_k": 0.6610348040151213,
    "kmeanspp_true_k": 0.47799453355942456,
    "fasterpam_true_k": 0.6332591166673989,
    "dpc_true_k": 0.464418212813848,
    "woa_true_k": 0.43174369685904485,
    "spectral_true_k": 0.6953684728687742
   },
   "pendigits": {
    "dmep_true_k": 0.5409351760630787,
    "kmeanspp_true_k": 0.5461129508493492,
    "fasterpam_true_k": 0.56452817451944,
    "dpc_true_k": 0.5292377561092437,
    "woa_true_k": 0.4623161560272454,
    "spectral_true_k": 0.6757019351293585
   }
  },
  "ranks": {
   "dmep_true_k": 3.3,
   "kmeanspp_true_k": 3.7666666666666666,
   "fasterpam_true_k": 3.8333333333333335,
   "dpc_true_k": 3.5,
   "woa_true_k": 4.066666666666666,
   "spectral_true_k": 2.533333333333333
  },
  "friedman_p": 0.18675443138462675,
  "nemenyi_cd": 1.9469206455323236,
  "beyond_cd_of_ref": [],
  "complete": [
   "iris",
   "wine",
   "seeds",
   "blobs_convex",
   "blobs_hard",
   "blobs_mild",
   "circles",
   "circles_noisy",
   "moons",
   "moons_noisy",
   "spirals",
   "breast_cancer",
   "banknote",
   "digits",
   "pendigits"
  ]
 },
 "nmi_free": {
  "cmp": {
   "sdps": {
    "banknote": "+",
    "pendigits": "+",
    "digits": "+",
    "seeds": "=",
    "breast_cancer": "=",
    "moons_noisy": "=",
    "wine": "=",
    "spirals": "=",
    "circles_noisy": "=",
    "iris": "=",
    "blobs_convex": "=",
    "blobs_hard": "=",
    "blobs_mild": "=",
    "circles": "=",
    "moons": "="
   },
   "random_search": {
    "digits": "+",
    "banknote": "+",
    "pendigits": "+",
    "breast_cancer": "=",
    "spirals": "=",
    "moons_noisy": "=",
    "circles_noisy": "=",
    "seeds": "=",
    "wine": "=",
    "iris": "=",
    "blobs_convex": "=",
    "blobs_hard": "=",
    "blobs_mild": "=",
    "circles": "=",
    "moons": "="
   },
   "dynmsc_geo": {
    "circles_noisy": "+",
    "seeds": "+",
    "blobs_hard": "-",
    "breast_cancer": "+",
    "wine": "+",
    "pendigits": "+",
    "digits": "+",
    "banknote": "+",
    "moons_noisy": "+",
    "spirals": "+",
    "iris": "=",
    "blobs_convex": "=",
    "blobs_mild": "=",
    "circles": "=",
    "moons": "="
   },
   "kmeanspp_ksel": {
    "circles": "+",
    "circles_noisy": "+",
    "spirals": "+",
    "seeds": "+",
    "wine": "-",
    "blobs_hard": "-",
    "moons_noisy": "+",
    "breast_cancer": "-",
    "moons": "+",
    "banknote": "=",
    "pendigits": "=",
    "digits": "=",
    "iris": "=",
    "blobs_convex": "=",
    "blobs_mild": "="
   },
   "woa_ksel": {
    "circles": "+",
    "circles_noisy": "+",
    "moons": "+",
    "spirals": "+",
    "banknote": "+",
    "blobs_hard": "-",
    "moons_noisy": "+",
    "breast_cancer": "-",
    "seeds": "+",
    "wine": "-",
    "digits": "=",
    "pendigits": "=",
    "iris": "=",
    "blobs_convex": "=",
    "blobs_mild": "="
   },
   "dynmsc_euclid": {
    "circles_noisy": "+",
    "seeds": "+",
    "blobs_hard": "-",
    "breast_cancer": "+",
    "wine": "+",
    "moons_noisy": "+",
    "moons": "+",
    "pendigits": "+",
    "spirals": "+",
    "circles": "+",
    "digits": "+",
    "banknote": "+",
    "iris": "=",
    "blobs_convex": "=",
    "blobs_mild": "="
   },
   "dbscan": {
    "iris": "+",
    "seeds": "+",
    "blobs_convex": "+",
    "blobs_hard": "-",
    "blobs_mild": "+",
    "circles": "+",
    "moons": "+",
    "breast_cancer": "+",
    "wine": "+",
    "moons_noisy": "-",
    "spirals": "+",
    "pendigits": "+",
    "banknote": "-",
    "circles_noisy": "-",
    "digits": "+"
   },
   "hdbscan": {
    "iris": "+",
    "seeds": "+",
    "blobs_hard": "-",
    "breast_cancer": "-",
    "wine": "+",
    "moons_noisy": "+",
    "spirals": "+",
    "circles_noisy": "-",
    "digits": "+",
    "banknote": "=",
    "pendigits": "=",
    "blobs_convex": "=",
    "blobs_mild": "=",
    "circles": "=",
    "moons": "="
   }
  },
  "medians": {
   "iris": {
    "dmep": 0.7336804366512104,
    "sdps": 0.7336804366512104,
    "random_search": 0.7336804366512104,
    "dynmsc_geo": 0.7336804366512104,
    "kmeanspp_ksel": 0.7336804366512104,
    "woa_ksel": 0.7336804366512104,
    "dynmsc_euclid": 0.7336804366512104,
    "dbscan": 0.6827137784179588,
    "hdbscan": 0.7174643320814476
   },
   "wine": {
    "dmep": 0.5861656873803656,
    "sdps": 0.5861656873803656,
    "random_search": 0.5861656873803656,
    "dynmsc_geo": 0.5748425876350484,
    "kmeanspp_ksel": 0.8758935341223069,
    "woa_ksel": 0.7743527264309363,
    "dynmsc_euclid": 0.015436438853383064,
    "dbscan": 0.043505982579101106,
    "hdbscan": 0.4295335041104386
   },
   "seeds": {
    "dmep": 0.5611506267782311,
    "sdps": 0.5611506267782311,
    "random_search": 0.5611506267782311,
    "dynmsc_geo": 0.5425117066207427,
    "kmeanspp_ksel": 0.5536300493586124,
    "woa_ksel": 0.5536300493586124,
    "dynmsc_euclid": 0.48714543123537773,
    "dbscan": 0.018317803745574388,
    "hdbscan": 0.3509408411789781
   },
   "blobs_convex": {
    "dmep": 1.0,
    "sdps": 1.0,
    "random_search": 1.0,
    "dynmsc_geo": 1.0,
    "kmeanspp_ksel": 1.0,
    "woa_ksel": 1.0,
    "dynmsc_euclid": 1.0,
    "dbscan": 0.8510477074012707,
    "hdbscan": 1.0
   },
   "blobs_hard": {
    "dmep": 0.840703738288394,
    "sdps": 0.840703738288394,
    "random_search": 0.840703738288394,
    "dynmsc_geo": 1.0,
    "kmeanspp_ksel": 0.9880512074209615,
    "woa_ksel": 1.0,
    "dynmsc_euclid": 1.0,
    "dbscan": 0.9365596463925698,
    "hdbscan": 1.0
   },
   "blobs_mild": {
    "dmep": 1.0,
    "sdps": 1.0,
    "random_search": 1.0,
    "dynmsc_geo": 1.0,
    "kmeanspp_ksel": 1.0,
    "woa_ksel": 1.0,
    "dynmsc_euclid": 1.0,
    "dbscan": 0.8901946471465432,
    "hdbscan": 1.0
   },
   "circles": {
    "dmep": 1.0,
    "sdps": 1.0,
    "random_search": 1.0,
    "dynmsc_geo": 1.0,
    "kmeanspp_ksel": 0.38783170330540806,
    "woa_ksel": 0.3859108148115026,
    "dynmsc_euclid": 0.3755723030412118,
    "dbscan": 0.5292362254513037,
    "hdbscan": 1.0
   },
   "circles_noisy": {
    "dmep": 0.4392569841396986,
    "sdps": 0.43245003517296254,
    "random_search": 0.45966792322818983,
    "dynmsc_geo": 0.40303413638582036,
    "kmeanspp_ksel": 0.3902441804540487,
    "woa_ksel": 0.3689518602258194,
    "dynmsc_euclid": 0.3777199140300891,
    "dbscan": 0.6041348865493317,
    "hdbscan": 0.5443902047374336
   },
   "moons": {
    "dmep": 1.0,
    "sdps": 1.0,
    "random_search": 1.0,
    "dynmsc_geo": 1.0,
    "kmeanspp_ksel": 0.4508126185709394,
    "woa_ksel": 0.484170081858438,
    "dynmsc_euclid": 0.4506595817635033,
    "dbscan": 0.5258220573803472,
    "hdbscan": 1.0
   },
   "moons_noisy": {
    "dmep": 0.5564269817760102,
    "sdps": 0.5564269817760102,
    "random_search": 0.5679952211744883,
    "dynmsc_geo": 0.5453345774667195,
    "kmeanspp_ksel": 0.3658831768530705,
    "woa_ksel": 0.3767871377512714,
    "dynmsc_euclid": 0.3757983146900943,
    "dbscan": 0.8023564695008958,
    "hdbscan": 0.28573117027853795
   },
   "spirals": {
    "dmep": 0.670516855707195,
    "sdps": 0.670516855707195,
    "random_search": 0.670516855707195,
    "dynmsc_geo": 0.4307093819326545,
    "kmeanspp_ksel": 0.3658936331985227,
    "woa_ksel": 0.3504330151235985,
    "dynmsc_euclid": 0.36640011437948056,
    "dbscan": 0.3716131008975776,
    "hdbscan": 0.41519323051128254
   },
   "breast_cancer": {
    "dmep": 0.21007529647545756,
    "sdps": 0.21007529647545756,
    "random_search": 0.2674966385742781,
    "dynmsc_geo": 0.010182219220269649,
    "kmeanspp_ksel": 0.5324078598532422,
    "woa_ksel": 0.5551336622930998,
    "dynmsc_euclid": 0.015085831621179303,
    "dbscan": 0.013533402425551058,
    "hdbscan": 0.212504733390165
   },
   "banknote": {
    "dmep": 0.4170587427573456,
    "sdps": 0.014038862386827071,
    "random_search": 0.014038862386827071,
    "dynmsc_geo": 0.014038862386827071,
    "kmeanspp_ksel": 0.34645132565239806,
    "woa_ksel": 0.04325085364006152,
    "dynmsc_euclid": 0.12185569804415895,
    "dbscan": 0.6264630907418829,
    "hdbscan": 0.3813048601669761
   },
   "digits": {
    "dmep": 0.7540128256919729,
    "sdps": 0.06297341201006428,
    "random_search": 0.08278564897533655,
    "dynmsc_geo": 0.001119270993432564,
    "kmeanspp_ksel": 0.7278902386804633,
    "woa_ksel": 0.5890713358270303,
    "dynmsc_euclid": 0.0011084607201607523,
    "dbscan": 0.006295202115944033,
    "hdbscan": 0.45539988726215325
   },
   "pendigits": {
    "dmep": 0.5924409387410985,
    "sdps": 0.333405658974696,
    "random_search": 0.3261754302316362,
    "dynmsc_geo": 0.0044358834007411216,
    "kmeanspp_ksel": 0.6251555448407555,
    "woa_ksel": 0.5850028315623187,
    "dynmsc_euclid": 0.04398556708407497,
    "dbscan": 0.01629476663783626,
    "hdbscan": 0.579247375268622
   }
  },
  "ranks": {
   "dmep": 3.533333333333333,
   "sdps": 4.533333333333333,
   "random_search": 4.133333333333334,
   "dynmsc_geo": 5.5,
   "kmeanspp_ksel": 4.7,
   "woa_ksel": 4.933333333333334,
   "dynmsc_euclid": 6.633333333333334,
   "dbscan": 6.266666666666667,
   "hdbscan": 4.766666666666667
  },
  "friedman_p": 0.016779553081934306,
  "nemenyi_cd": 3.102,
  "beyond_cd_of_ref": [],
  "complete": [
   "iris",
   "wine",
   "seeds",
   "blobs_convex",
   "blobs_hard",
   "blobs_mild",
   "circles",
   "circles_noisy",
   "moons",
   "moons_noisy",
   "spirals",
   "breast_cancer",
   "banknote",
   "digits",
   "pendigits"
  ]
 },
 "nmi_truek": {
  "cmp": {
   "kmeanspp_true_k": {
    "digits": "+",
    "moons": "+",
    "spirals": "+",
    "pendigits": "+",
    "seeds": "-",
    "iris": "+",
    "blobs_hard": "-",
    "wine": "-",
    "moons_noisy": "+",
    "breast_cancer": "-",
    "circles": "+",
    "circles_noisy": "+",
    "banknote": "+",
    "blobs_convex": "=",
    "blobs_mild": "="
   },
   "fasterpam_true_k": {
    "pendigits": "+",
    "moons_noisy": "+",
    "spirals": "+",
    "breast_cancer": "-",
    "wine": "-",
    "moons": "+",
    "blobs_hard": "-",
    "circles": "+",
    "digits": "+",
    "circles_noisy": "+",
    "banknote": "+",
    "iris": "-",
    "seeds": "+",
    "blobs_convex": "=",
    "blobs_mild": "="
   },
   "dpc_true_k": {
    "digits": "+",
    "iris": "+",
    "circles": "+",
    "moons_noisy": "-",
    "spirals": "+",
    "breast_cancer": "+",
    "seeds": "-",
    "blobs_hard": "-",
    "circles_noisy": "+",
    "banknote": "-",
    "pendigits": "=",
    "wine": "=",
    "blobs_convex": "=",
    "blobs_mild": "=",
    "moons": "="
   },
   "woa_true_k": {
    "digits": "+",
    "pendigits": "+",
    "blobs_hard": "-",
    "circles": "+",
    "spirals": "+",
    "moons": "+",
    "breast_cancer": "-",
    "circles_noisy": "+",
    "moons_noisy": "+",
    "wine": "-",
    "seeds": "=",
    "iris": "=",
    "banknote": "=",
    "blobs_convex": "=",
    "blobs_mild": "="
   },
   "spectral_true_k": {
    "pendigits": "-",
    "iris": "+",
    "moons_noisy": "+",
    "spirals": "+",
    "breast_cancer": "-",
    "seeds": "-",
    "digits": "-",
    "blobs_hard": "-",
    "wine": "-",
    "circles_noisy": "-",
    "banknote": "+",
    "blobs_convex": "=",
    "blobs_mild": "=",
    "circles": "=",
    "moons": "="
   }
  },
  "medians": {
   "iris": {
    "dmep_true_k": 0.6853690612634563,
    "kmeanspp_true_k": 0.659486892724918,
    "fasterpam_true_k": 0.7004099176605741,
    "dpc_true_k": 0.6548220287056097,
    "woa_true_k": 0.6710286149364278,
    "spectral_true_k": 0.5238115441467669
   },
   "wine": {
    "dmep_true_k": 0.560216101517061,
    "kmeanspp_true_k": 0.8758935341223069,
    "fasterpam_true_k": 0.7829064271769635,
    "dpc_true_k": 0.5794317427720191,
    "woa_true_k": 0.7565994133189045,
    "spectral_true_k": 0.8609456714542116
   },
   "seeds": {
    "dmep_true_k": 0.7257288872522318,
    "kmeanspp_true_k": 0.727864144698467,
    "fasterpam_true_k": 0.7143767988050097,
    "dpc_true_k": 0.7563818404226968,
    "woa_true_k": 0.703171827615328,
    "spectral_true_k": 0.7339785813909092
   },
   "blobs_convex": {
    "dmep_true_k": 1.0,
    "kmeanspp_true_k": 1.0,
    "fasterpam_true_k": 1.0,
    "dpc_true_k": 1.0,
    "woa_true_k": 1.0,
    "spectral_true_k": 1.0
   },
   "blobs_hard": {
    "dmep_true_k": 0.792595731664677,
    "kmeanspp_true_k": 0.9880512074209615,
    "fasterpam_true_k": 0.9880512074209615,
    "dpc_true_k": 1.0,
    "woa_true_k": 0.9880512074209615,
    "spectral_true_k": 1.0
   },
   "blobs_mild": {
    "dmep_true_k": 1.0,
    "kmeanspp_true_k": 1.0,
    "fasterpam_true_k": 1.0,
    "dpc_true_k": 1.0,
    "woa_true_k": 1.0,
    "spectral_true_k": 1.0
   },
   "circles": {
    "dmep_true_k": 1.0,
    "kmeanspp_true_k": 1.1543852922255368e-05,
    "fasterpam_true_k": 1.1543852922255368e-05,
    "dpc_true_k": 0.004621965256603598,
    "woa_true_k": 1.1553914438397045e-05,
    "spectral_true_k": 1.0
   },
   "circles_noisy": {
    "dmep_true_k": 0.2906725575347775,
    "kmeanspp_true_k": 0.0,
    "fasterpam_true_k": 4.6170754553780054e-05,
    "dpc_true_k": 0.02481254905000337,
    "woa_true_k": 4.636855266416194e-05,
    "spectral_true_k": 0.4443600614333269
   },
   "moons": {
    "dmep_true_k": 1.0,
    "kmeanspp_true_k": 0.3805599158138818,
    "fasterpam_true_k": 0.4321658944356563,
    "dpc_true_k": 1.0,
    "woa_true_k": 0.42045854523161363,
    "spectral_true_k": 1.0
   },
   "moons_noisy": {
    "dmep_true_k": 0.5564269817760102,
    "kmeanspp_true_k": 0.3658831768530705,
    "fasterpam_true_k": 0.400274801207138,
    "dpc_true_k": 0.5921459470830396,
    "woa_true_k": 0.3981438446253838,
    "spectral_true_k": 0.4861454482584658
   },
   "spirals": {
    "dmep_true_k": 0.670516855707195,
    "kmeanspp_true_k": 0.020456180470537724,
    "fasterpam_true_k": 0.019646106352248553,
    "dpc_true_k": 0.011682947522964593,
    "woa_true_k": 0.020073849044989843,
    "spectral_true_k": 0.5301510681963308
   },
   "breast_cancer": {
    "dmep_true_k": 0.21007529647545756,
    "kmeanspp_true_k": 0.5324078598532422,
    "fasterpam_true_k": 0.49107103300196786,
    "dpc_true_k": 0.006580216311576422,
    "woa_true_k": 0.5460580999727744,
    "spectral_true_k": 0.6052143805397155
   },
   "banknote": {
    "dmep_true_k": 0.014038862386827071,
    "kmeanspp_true_k": 0.010642014990965471,
    "fasterpam_true_k": 0.012727492146837988,
    "dpc_true_k": 0.8757314665161645,
    "woa_true_k": 0.023103255922112566,
    "spectral_true_k": 8.46389002529652e-06
   },
   "digits": {
    "dmep_true_k": 0.7687023633269883,
    "kmeanspp_true_k": 0.6319564097772313,
    "fasterpam_true_k": 0.7095171115338215,
    "dpc_true_k": 0.6701442518994997,
    "woa_true_k": 0.5585630789438587,
    "spectral_true_k": 0.8038440809796168
   },
   "pendigits": {
    "dmep_true_k": 0.7448367558926599,
    "kmeanspp_true_k": 0.6886215685174548,
    "fasterpam_true_k": 0.671064053321524,
    "dpc_true_k": 0.7307623288184717,
    "woa_true_k": 0.6118007321905917,
    "spectral_true_k": 0.792862840326008
   }
  },
  "ranks": {
   "dmep_true_k": 3.033333333333333,
   "kmeanspp_true_k": 4.166666666666667,
   "fasterpam_true_k": 3.966666666666667,
   "dpc_true_k": 3.2333333333333334,
   "woa_true_k": 4.133333333333334,
   "spectral_true_k": 2.466666666666667
  },
  "friedman_p": 0.031350104905118144,
  "nemenyi_cd": 1.9469206455323236,
  "beyond_cd_of_ref": [],
  "complete": [
   "iris",
   "wine",
   "seeds",
   "blobs_convex",
   "blobs_hard",
   "blobs_mild",
   "circles",
   "circles_noisy",
   "moons",
   "moons_noisy",
   "spirals",
   "breast_cancer",
   "banknote",
   "digits",
   "pendigits"
  ]
 },
 "sil_free": {
  "cmp": {
   "sdps": {
    "pendigits": "+",
    "banknote": "-",
    "moons_noisy": "=",
    "digits": "-",
    "breast_cancer": "=",
    "blobs_hard": "=",
    "spirals": "=",
    "wine": "=",
    "circles_noisy": "=",
    "seeds": "=",
    "iris": "=",
    "blobs_convex": "=",
    "blobs_mild": "=",
    "circles": "=",
    "moons": "="
   },
   "random_search": {
    "banknote": "-",
    "blobs_hard": "-",
    "breast_cancer": "+",
    "digits": "=",
    "pendigits": "=",
    "circles_noisy": "=",
    "spirals": "=",
    "moons_noisy": "=",
    "seeds": "=",
    "wine": "=",
    "iris": "=",
    "blobs_convex": "=",
    "blobs_mild": "=",
    "circles": "=",
    "moons": "="
   },
   "dynmsc_geo": {
    "seeds": "+",
    "blobs_hard": "-",
    "breast_cancer": "-",
    "moons_noisy": "-",
    "wine": "-",
    "pendigits": "-",
    "digits": "-",
    "banknote": "-",
    "spirals": "-",
    "circles_noisy": "=",
    "iris": "=",
    "blobs_convex": "=",
    "blobs_mild": "=",
    "circles": "=",
    "moons": "="
   },
   "kmeanspp_ksel": {
    "circles": "-",
    "circles_noisy": "-",
    "digits": "-",
    "banknote": "-",
    "seeds": "-",
    "blobs_hard": "-",
    "wine": "-",
    "breast_cancer": "+",
    "moons_noisy": "-",
    "moons": "-",
    "spirals": "-",
    "pendigits": "=",
    "iris": "=",
    "blobs_convex": "=",
    "blobs_mild": "="
   },
   "woa_ksel": {
    "circles": "-",
    "moons": "-",
    "spirals": "-",
    "banknote": "-",
    "blobs_hard": "-",
    "moons_noisy": "-",
    "breast_cancer": "+",
    "digits": "+",
    "wine": "-",
    "seeds": "=",
    "pendigits": "=",
    "circles_noisy": "=",
    "iris": "=",
    "blobs_convex": "=",
    "blobs_mild": "="
   },
   "dynmsc_euclid": {
    "circles_noisy": "-",
    "seeds": "+",
    "blobs_hard": "-",
    "breast_cancer": "-",
    "wine": "+",
    "moons_noisy": "-",
    "moons": "-",
    "spirals": "-",
    "circles": "-",
    "digits": "-",
    "banknote": "-",
    "pendigits": "-",
    "iris": "=",
    "blobs_convex": "=",
    "blobs_mild": "="
   },
   "dbscan": {
    "iris": "+",
    "seeds": "+",
    "blobs_convex": "+",
    "blobs_hard": "-",
    "blobs_mild": "+",
    "circles": "+",
    "moons": "+",
    "breast_cancer": "-",
    "wine": "+",
    "moons_noisy": "+",
    "spirals": "-",
    "banknote": "+",
    "circles_noisy": "+",
    "digits": "-",
    "pendigits": "+"
   },
   "hdbscan": {
    "iris": "+",
    "seeds": "+",
    "blobs_hard": "-",
    "breast_cancer": "+",
    "wine": "+",
    "moons_noisy": "+",
    "spirals": "-",
    "pendigits": "+",
    "banknote": "+",
    "circles_noisy": "+",
    "digits": "+",
    "blobs_convex": "=",
    "blobs_mild": "=",
    "circles": "=",
    "moons": "="
   }
  },
  "medians": {
   "iris": {
    "dmep": 0.5817500491982808,
    "sdps": 0.5817500491982808,
    "random_search": 0.5817500491982808,
    "dynmsc_geo": 0.5817500491982808,
    "kmeanspp_ksel": 0.5817500491982808,
    "woa_ksel": 0.5817500491982808,
    "dynmsc_euclid": 0.5817500491982808,
    "dbscan": 0.5484619495682516,
    "hdbscan": 0.49486290250095627
   },
   "wine": {
    "dmep": 0.26698543292898347,
    "sdps": 0.26698543292898347,
    "random_search": 0.26698543292898347,
    "dynmsc_geo": 0.2675389479842696,
    "kmeanspp_ksel": 0.2848589191898987,
    "woa_ksel": 0.2708117375236221,
    "dynmsc_euclid": 0.2008187460925917,
    "dbscan": 0.23001752380936497,
    "hdbscan": 0.1381281323325288
   },
   "seeds": {
    "dmep": 0.46506583509934324,
    "sdps": 0.46506583509934324,
    "random_search": 0.46506583509934324,
    "dynmsc_geo": 0.464553415179568,
    "kmeanspp_ksel": 0.46577247686580914,
    "woa_ksel": 0.4641203187570526,
    "dynmsc_euclid": 0.45897440709444165,
    "dbscan": 0.19373291820189056,
    "hdbscan": 0.09360732057382865
   },
   "blobs_convex": {
    "dmep": 0.8544203104760645,
    "sdps": 0.8544203104760645,
    "random_search": 0.8544203104760645,
    "dynmsc_geo": 0.8544203104760645,
    "kmeanspp_ksel": 0.8544203104760645,
    "woa_ksel": 0.8544203104760645,
    "dynmsc_euclid": 0.8544203104760645,
    "dbscan": 0.5678961450185109,
    "hdbscan": 0.8544203104760645
   },
   "blobs_hard": {
    "dmep": 0.7061417011574417,
    "sdps": 0.7061417011574417,
    "random_search": 0.7064011290045207,
    "dynmsc_geo": 0.884608764036505,
    "kmeanspp_ksel": 0.8838186750804663,
    "woa_ksel": 0.884608764036505,
    "dynmsc_euclid": 0.884608764036505,
    "dbscan": 0.853108090606994,
    "hdbscan": 0.884608764036505
   },
   "blobs_mild": {
    "dmep": 0.8995680813014961,
    "sdps": 0.8995680813014961,
    "random_search": 0.8995680813014961,
    "dynmsc_geo": 0.8995680813014961,
    "kmeanspp_ksel": 0.8995680813014961,
    "woa_ksel": 0.8995680813014961,
    "dynmsc_euclid": 0.8995680813014961,
    "dbscan": 0.7305884406931623,
    "hdbscan": 0.8995680813014961
   },
   "circles": {
    "dmep": 0.11154528106131618,
    "sdps": 0.11154528106131618,
    "random_search": 0.11154528106131618,
    "dynmsc_geo": 0.11154528106131618,
    "kmeanspp_ksel": 0.5030225255904386,
    "woa_ksel": 0.45980639320100736,
    "dynmsc_euclid": 0.5002021418064064,
    "dbscan": 0.04182796750407608,
    "hdbscan": 0.11154528106131618
   },
   "circles_noisy": {
    "dmep": 0.44132248013686115,
    "sdps": 0.42275246898605007,
    "random_search": 0.35438963870570417,
    "dynmsc_geo": 0.41518471208314545,
    "kmeanspp_ksel": 0.47786321112136426,
    "woa_ksel": 0.42662300856665936,
    "dynmsc_euclid": 0.47710523348126355,
    "dbscan": 0.08634254595814563,
    "hdbscan": -0.09486782585371888
   },
   "moons": {
    "dmep": 0.39044907888561203,
    "sdps": 0.39044907888561203,
    "random_search": 0.39044907888561203,
    "dynmsc_geo": 0.39044907888561203,
    "kmeanspp_ksel": 0.5299563346192652,
    "woa_ksel": 0.5023652460001882,
    "dynmsc_euclid": 0.5311228592947853,
    "dbscan": 0.2751649638356331,
    "hdbscan": 0.39044907888561203
   },
   "moons_noisy": {
    "dmep": 0.4631652076920971,
    "sdps": 0.4631652076920971,
    "random_search": 0.4614973322209589,
    "dynmsc_geo": 0.4651495612256249,
    "kmeanspp_ksel": 0.47829498902093953,
    "woa_ksel": 0.4772664334587074,
    "dynmsc_euclid": 0.4784747554950085,
    "dbscan": 0.03739703929725476,
    "hdbscan": -0.039313548990483616
   },
   "spirals": {
    "dmep": 0.024930853168963055,
    "sdps": 0.024930853168963055,
    "random_search": 0.024930853168963055,
    "dynmsc_geo": 0.25346587700375933,
    "kmeanspp_ksel": 0.5238176566598673,
    "woa_ksel": 0.4596213277378273,
    "dynmsc_euclid": 0.5272225037704059,
    "dbscan": 0.29433334788585946,
    "hdbscan": 0.2875053491118515
   },
   "breast_cancer": {
    "dmep": 0.37509050108752423,
    "sdps": 0.37509050108752423,
    "random_search": 0.350939207913772,
    "dynmsc_geo": 0.6606668813897673,
    "kmeanspp_ksel": 0.34338224069077816,
    "woa_ksel": 0.34635562431704664,
    "dynmsc_euclid": 0.6339782218419878,
    "dbscan": 0.5575272332388987,
    "hdbscan": -0.028215016735819647
   },
   "banknote": {
    "dmep": 0.2625377370069203,
    "sdps": 0.31666597242744,
    "random_search": 0.31666597242744,
    "dynmsc_geo": 0.31666597242744,
    "kmeanspp_ksel": 0.37578061336184515,
    "woa_ksel": 0.32631252840592584,
    "dynmsc_euclid": 0.3915811495647615,
    "dbscan": -0.018605758942488195,
    "hdbscan": -0.04709708816308665
   },
   "digits": {
    "dmep": 0.12681004810994673,
    "sdps": 0.14426105941681536,
    "random_search": 0.15205622491058013,
    "dynmsc_geo": 0.7796526771653738,
    "kmeanspp_ksel": 0.16395536780665815,
    "woa_ksel": 0.11154078928324437,
    "dynmsc_euclid": 0.7885900752186433,
    "dbscan": 0.5733746746638875,
    "hdbscan": -0.07856713615529545
   },
   "pendigits": {
    "dmep": 0.20616383516110753,
    "sdps": 0.1830838308524479,
    "random_search": 0.18167628019375243,
    "dynmsc_geo": 0.36888869709198463,
    "kmeanspp_ksel": 0.2903642337854946,
    "woa_ksel": 0.25507128007774865,
    "dynmsc_euclid": 0.2477767258159713,
    "dbscan": 0.1544677208975036,
    "hdbscan": 0.08132791680878554
   }
  },
  "ranks": {
   "dmep": 5.433333333333334,
   "sdps": 5.433333333333334,
   "random_search": 5.666666666666667,
   "dynmsc_geo": 4.033333333333333,
   "kmeanspp_ksel": 2.933333333333333,
   "woa_ksel": 4.033333333333333,
   "dynmsc_euclid": 3.033333333333333,
   "dbscan": 7.133333333333334,
   "hdbscan": 7.3
  },
  "friedman_p": 5.38773487291042e-08,
  "nemenyi_cd": 3.102,
  "beyond_cd_of_ref": [],
  "complete": [
   "iris",
   "wine",
   "seeds",
   "blobs_convex",
   "blobs_hard",
   "blobs_mild",
   "circles",
   "circles_noisy",
   "moons",
   "moons_noisy",
   "spirals",
   "breast_cancer",
   "banknote",
   "digits",
   "pendigits"
  ]
 },
 "sil_truek": {
  "cmp": {
   "kmeanspp_true_k": {
    "digits": "-",
    "pendigits": "-",
    "moons": "-",
    "spirals": "-",
    "iris": "+",
    "blobs_hard": "-",
    "breast_cancer": "+",
    "wine": "-",
    "moons_noisy": "-",
    "circles": "-",
    "circles_noisy": "-",
    "seeds": "+",
    "banknote": "=",
    "blobs_convex": "=",
    "blobs_mild": "="
   },
   "fasterpam_true_k": {
    "moons_noisy": "-",
    "spirals": "-",
    "breast_cancer": "+",
    "pendigits": "-",
    "blobs_hard": "-",
    "iris": "+",
    "moons": "-",
    "circles": "-",
    "circles_noisy": "-",
    "digits": "-",
    "wine": "-",
    "seeds": "+",
    "banknote": "=",
    "blobs_convex": "=",
    "blobs_mild": "="
   },
   "dpc_true_k": {
    "digits": "+",
    "pendigits": "+",
    "iris": "+",
    "circles": "-",
    "moons_noisy": "+",
    "spirals": "-",
    "breast_cancer": "+",
    "blobs_hard": "-",
    "wine": "+",
    "circles_noisy": "-",
    "banknote": "+",
    "seeds": "+",
    "blobs_convex": "=",
    "blobs_mild": "=",
    "moons": "="
   },
   "woa_true_k": {
    "blobs_hard": "-",
    "iris": "+",
    "spirals": "-",
    "moons": "-",
    "breast_cancer": "+",
    "circles": "-",
    "circles_noisy": "-",
    "moons_noisy": "-",
    "wine": "-",
    "digits": "+",
    "banknote": "=",
    "seeds": "=",
    "pendigits": "=",
    "blobs_convex": "=",
    "blobs_mild": "="
   },
   "spectral_true_k": {
    "digits": "-",
    "iris": "+",
    "moons_noisy": "+",
    "spirals": "-",
    "breast_cancer": "+",
    "blobs_hard": "-",
    "wine": "-",
    "circles_noisy": "+",
    "banknote": "+",
    "seeds": "+",
    "pendigits": "=",
    "blobs_convex": "=",
    "blobs_mild": "=",
    "circles": "=",
    "moons": "="
   }
  },
  "medians": {
   "iris": {
    "dmep_true_k": 0.4920898922342904,
    "kmeanspp_true_k": 0.45994823920518635,
    "fasterpam_true_k": 0.4507912098994463,
    "dpc_true_k": 0.4774642479014309,
    "woa_true_k": 0.4546441797943181,
    "spectral_true_k": 0.4034804386112206
   },
   "wine": {
    "dmep_true_k": 0.19767538276891883,
    "kmeanspp_true_k": 0.2848589191898987,
    "fasterpam_true_k": 0.2676220575785755,
    "dpc_true_k": 0.16170280274913107,
    "woa_true_k": 0.27294493104462136,
    "spectral_true_k": 0.2828499553125854
   },
   "seeds": {
    "dmep_true_k": 0.40197262119479615,
    "kmeanspp_true_k": 0.40072705527512986,
    "fasterpam_true_k": 0.39816674039464184,
    "dpc_true_k": 0.39296362365521187,
    "woa_true_k": 0.39350895004388897,
    "spectral_true_k": 0.3973736884711418
   },
   "blobs_convex": {
    "dmep_true_k": 0.8544203104760645,
    "kmeanspp_true_k": 0.8544203104760645,
    "fasterpam_true_k": 0.8544203104760645,
    "dpc_true_k": 0.8544203104760645,
    "woa_true_k": 0.8544203104760645,
    "spectral_true_k": 0.8544203104760645
   },
   "blobs_hard": {
    "dmep_true_k": 0.47093390327924545,
    "kmeanspp_true_k": 0.8838186750804663,
    "fasterpam_true_k": 0.8838186750804663,
    "dpc_true_k": 0.884608764036505,
    "woa_true_k": 0.8838186750804663,
    "spectral_true_k": 0.884608764036505
   },
   "blobs_mild": {
    "dmep_true_k": 0.8995680813014961,
    "kmeanspp_true_k": 0.8995680813014961,
    "fasterpam_true_k": 0.8995680813014961,
    "dpc_true_k": 0.8995680813014961,
    "woa_true_k": 0.8995680813014961,
    "spectral_true_k": 0.8995680813014961
   },
   "circles": {
    "dmep_true_k": 0.11154528106131618,
    "kmeanspp_true_k": 0.3571596939047073,
    "fasterpam_true_k": 0.3515706248795871,
    "dpc_true_k": 0.34904313857908764,
    "woa_true_k": 0.3521920998671033,
    "spectral_true_k": 0.11154528106131618
   },
   "circles_noisy": {
    "dmep_true_k": 0.2620325289906323,
    "kmeanspp_true_k": 0.35756265535472065,
    "fasterpam_true_k": 0.3490842607838322,
    "dpc_true_k": 0.29897606321038744,
    "woa_true_k": 0.3510431070744536,
    "spectral_true_k": 0.22607907176134115
   },
   "moons": {
    "dmep_true_k": 0.39044907888561203,
    "kmeanspp_true_k": 0.4980042153965829,
    "fasterpam_true_k": 0.4864628090467199,
    "dpc_true_k": 0.39044907888561203,
    "woa_true_k": 0.47916644196259905,
    "spectral_true_k": 0.39044907888561203
   },
   "moons_noisy": {
    "dmep_true_k": 0.4631652076920971,
    "kmeanspp_true_k": 0.47829498902093953,
    "fasterpam_true_k": 0.4786591896967145,
    "dpc_true_k": 0.3088401187012251,
    "woa_true_k": 0.47690342403523484,
    "spectral_true_k": 0.4602280672409553
   },
   "spirals": {
    "dmep_true_k": 0.024930853168963055,
    "kmeanspp_true_k": 0.3710238754682773,
    "fasterpam_true_k": 0.370302313697489,
    "dpc_true_k": 0.3527157707853719,
    "woa_true_k": 0.36821098826826826,
    "spectral_true_k": 0.02753274130429716
   },
   "breast_cancer": {
    "dmep_true_k": 0.37509050108752423,
    "kmeanspp_true_k": 0.34338224069077816,
    "fasterpam_true_k": 0.3491337093300296,
    "dpc_true_k": 0.21589241884491353,
    "woa_true_k": 0.349810492501068,
    "spectral_true_k": 0.3316943403750349
   },
   "banknote": {
    "dmep_true_k": 0.36030956653091495,
    "kmeanspp_true_k": 0.3290554628235268,
    "fasterpam_true_k": 0.331061451515751,
    "dpc_true_k": 0.1995169004020072,
    "woa_true_k": 0.325842398410499,
    "spectral_true_k": 0.2689917652528938
   },
   "digits": {
    "dmep_true_k": 0.11210216919608862,
    "kmeanspp_true_k": 0.14434048871948923,
    "fasterpam_true_k": 0.12385979294340488,
    "dpc_true_k": -0.003124461805734406,
    "woa_true_k": 0.09591915857608954,
    "spectral_true_k": 0.13326859656293652
   },
   "pendigits": {
    "dmep_true_k": 0.22076433741480855,
    "kmeanspp_true_k": 0.2839134934931671,
    "fasterpam_true_k": 0.2563462343288061,
    "dpc_true_k": 0.13545572795746472,
    "woa_true_k": 0.23401401187153928,
    "spectral_true_k": 0.2242592133799169
   }
  },
  "ranks": {
   "dmep_true_k": 3.7666666666666666,
   "kmeanspp_true_k": 2.1333333333333333,
   "fasterpam_true_k": 2.933333333333333,
   "dpc_true_k": 4.633333333333334,
   "woa_true_k": 3.3333333333333335,
   "spectral_true_k": 4.2
  },
  "friedman_p": 0.0009895085921848095,
  "nemenyi_cd": 1.9469206455323236,
  "beyond_cd_of_ref": [],
  "complete": [
   "iris",
   "wine",
   "seeds",
   "blobs_convex",
   "blobs_hard",
   "blobs_mild",
   "circles",
   "circles_noisy",
   "moons",
   "moons_noisy",
   "spirals",
   "breast_cancer",
   "banknote",
   "digits",
   "pendigits"
  ]
 },
 "kfound_exact": {
  "dmep": 7,
  "sdps": 8,
  "dynmsc_geo": 8,
  "kmeanspp_ksel": 6,
  "woa_ksel": 7,
  "dynmsc_euclid": 6,
  "hdbscan": 7,
  "dbscan": 0
 },
 "optim": {
  "iris": {
   "fstar": -0.90526559737606,
   "dmep": [
    -0.9052655973760603,
    2.2584051416334807e-16,
    -0.90526559737606,
    -2.45281170044056e-14
   ],
   "sdps": [
    -0.9046077835725624,
    0.000968995208919143,
    -0.90526559737606,
    0.07266528247668996
   ],
   "random_search": [
    -0.9021242649521345,
    0.001401779280306033,
    -0.90526559737606,
    0.3470067163748193
   ],
   "vs_sdps": "=",
   "vs_rs": "+",
   "p_sdps": 0.007962301575908116,
   "p_rs": 2.069519258178427e-05
  },
  "wine": {
   "fstar": -0.6351926778974409,
   "dmep": [
    -0.6350191958625228,
    0.0009502002384646155,
    -0.6351926778974409,
    0.027311718310800915
   ],
   "sdps": [
    -0.6335969375899333,
    0.004050618127076597,
    -0.6351926778974409,
    0.25122145815498415
   ],
   "random_search": [
    -0.6190264744095781,
    0.012148461309355173,
    -0.6351926778974409,
    2.545086561982223
   ],
   "vs_sdps": "=",
   "vs_rs": "+",
   "p_sdps": 0.0885248443724136,
   "p_rs": 3.1245179963910524e-05
  },
  "seeds": {
   "fstar": -0.6742348017369069,
   "dmep": [
    -0.6742348017369071,
    2.2584051416334807e-16,
    -0.6742348017369069,
    -3.293283057371389e-14
   ],
   "sdps": [
    -0.6735701075482269,
    0.0010825895030165302,
    -0.6742348017369069,
    0.09858497172908498
   ],
   "random_search": [
    -0.6657119746978046,
    0.005791715775422416,
    -0.6742348017369069,
    1.2640740313532384
   ],
   "vs_sdps": "=",
   "vs_rs": "+",
   "p_sdps": 0.01988374327956194,
   "p_rs": 3.1245179963910524e-05
  },
  "blobs_convex": {
   "fstar": -0.9529834680952173,
   "dmep": [
    -0.952983468095217,
    3.387607712450221e-16,
    -0.9529834680952173,
    3.4949914509353125e-14
   ],
   "sdps": [
    -0.9525633566904463,
    0.0008093043103078786,
    -0.9529834680952173,
    0.04408380825436989
   ],
   "random_search": [
    -0.9466771212060777,
    0.0031086530622027246,
    -0.9516882124307791,
    0.6617477742551416
   ],
   "vs_sdps": "+",
   "vs_rs": "+",
   "p_sdps": 0.00102428574307503,
   "p_rs": 2.069519258178427e-05
  },
  "blobs_hard": {
   "fstar": -0.8671467347684853,
   "dmep": [
    -0.8671467347684855,
    2.2584051416334807e-16,
    -0.8671467347684853,
    -2.5606347348388938e-14
   ],
   "sdps": [
    -0.8666582738199137,
    0.0006486564028553389,
    -0.8671467347684853,
    0.05632967628044982
   ],
   "random_search": [
    -0.8625672798411811,
    0.002148494505228711,
    -0.8666749556363126,
    0.5281061144198167
   ],
   "vs_sdps": "=",
   "vs_rs": "+",
   "p_sdps": 0.007962301575908116,
   "p_rs": 2.069519258178427e-05
  },
  "blobs_mild": {
   "fstar": -0.976506538265984,
   "dmep": [
    -0.9765065382659839,
    1.1292025708167404e-16,
    -0.976506538265984,
    1.136933528982425e-14
   ],
   "sdps": [
    -0.9763112297515629,
    0.00019245871145094937,
    -0.976506538265984,
    0.020000738015321682
   ],
   "random_search": [
    -0.9743649276330391,
    0.0009310707822807274,
    -0.9763561476218605,
    0.21931349653304583
   ],
   "vs_sdps": "+",
   "vs_rs": "+",
   "p_sdps": 0.0003367755454484828,
   "p_rs": 2.069519258178427e-05
  },
  "circles": {
   "fstar": -0.849050595887255,
   "dmep": [
    -0.8490349599582767,
    8.564151009014683e-05,
    -0.849050595887255,
    0.0018415779994715175
   ],
   "sdps": [
    -0.8490198775323408,
    5.237761075948085e-05,
    -0.849050595887255,
    0.0036179651793417215
   ],
   "random_search": [
    -0.848393214919476,
    0.0005250717780982921,
    -0.8489962439349998,
    0.0774254173971868
   ],
   "vs_sdps": "=",
   "vs_rs": "+",
   "p_sdps": 0.0885248443724136,
   "p_rs": 3.1245179963910524e-05
  },
  "circles_noisy": {
   "fstar": -0.6474718063309542,
   "dmep": [
    -0.6397373151942773,
    0.005716242168791833,
    -0.6466689632462964,
    1.1945680199584519
   ],
   "sdps": [
    -0.6198672227768779,
    0.013586656988280005,
    -0.6358058353769379,
    4.263441787605237
   ],
   "random_search": [
    -0.5810547999190268,
    0.008928666038834571,
    -0.6043762386739984,
    10.257899380715047
   ],
   "vs_sdps": "+",
   "vs_rs": "+",
   "p_sdps": 2.7939677238464355e-08,
   "p_rs": 2.7939677238464355e-08
  },
  "moons": {
   "fstar": -0.8903338563952644,
   "dmep": [
    -0.8903338563952646,
    2.2584051416334807e-16,
    -0.8903338563952644,
    -2.4939476728879376e-14
   ],
   "sdps": [
    -0.8902251758195152,
    0.0002498732746296076,
    -0.8903338563952644,
    0.012206721666097058
   ],
   "random_search": [
    -0.8884960451692735,
    0.0012830707834473154,
    -0.8903338563952644,
    0.20641821186400186
   ],
   "vs_sdps": "=",
   "vs_rs": "+",
   "p_sdps": 0.021481965134201118,
   "p_rs": 2.6450770445692103e-05
  },
  "moons_noisy": {
   "fstar": -0.6515209441092291,
   "dmep": [
    -0.6501688579533954,
    0.007405680872406186,
    -0.6515209441092291,
    0.2075276578686669
   ],
   "sdps": [
    -0.6503517696732004,
    0.001597526503700973,
    -0.6515209441092291,
    0.17945308536891688
   ],
   "random_search": [
    -0.6430120458141879,
    0.004039666545118706,
    -0.6498524559508001,
    1.306005335971926
   ],
   "vs_sdps": "=",
   "vs_rs": "+",
   "p_sdps": 0.0885248443724136,
   "p_rs": 9.318930440897946e-05
  },
  "spirals": {
   "fstar": -0.7593713185852629,
   "dmep": [
    -0.7567250290100378,
    0.004522138704428186,
    -0.7593713185852629,
    0.3484842672429602
   ],
   "sdps": [
    -0.7592540844877678,
    0.00020599632520355415,
    -0.7593713185852629,
    0.015438309905291218
   ],
   "random_search": [
    -0.7558310799308543,
    0.0031277951020973133,
    -0.7593713185852629,
    0.466206527394813
   ],
   "vs_sdps": "=",
   "vs_rs": "=",
   "p_sdps": 0.0885248443724136,
   "p_rs": 0.1765260155886903
  },
  "breast_cancer": {
   "fstar": -0.6369230514605578,
   "dmep": [
    -0.6369230514605576,
    2.2584051416334807e-16,
    -0.6369230514605578,
    3.486207704617544e-14
   ],
   "sdps": [
    -0.625491388478006,
    0.02427095477724715,
    -0.6369230514605578,
    1.7948263854381388
   ],
   "random_search": [
    -0.5448046807702533,
    0.033454240155595207,
    -0.6313811448362786,
    14.463029792855442
   ],
   "vs_sdps": "=",
   "vs_rs": "+",
   "p_sdps": 0.020779286788265808,
   "p_rs": 2.069519258178427e-05
  },
  "banknote": {
   "fstar": -0.8704852334724905,
   "dmep": [
    -0.620567577448845,
    0.02418805988218871,
    -0.7325507674373091,
    28.71015456823869
   ],
   "sdps": [
    -0.7577366668656885,
    0.12823262464997712,
    -0.8704852334724905,
    12.952381300832844
   ],
   "random_search": [
    -0.7832848682510901,
    0.11026457948326454,
    -0.8636788665407598,
    10.017443360129802
   ],
   "vs_sdps": "-",
   "vs_rs": "-",
   "p_sdps": 0.0022558067166241276,
   "p_rs": 1.0823830962181091e-05
  },
  "digits": {
   "fstar": -0.5165789522323937,
   "dmep": [
    -0.4541195363448862,
    0.016633071472817042,
    -0.5133737455385168,
    12.09097188679279
   ],
   "sdps": [
    -0.47824739525185567,
    0.04046200981638888,
    -0.5165789522323937,
    7.420270766915371
   ],
   "random_search": [
    -0.43658079594758,
    0.028090143738472722,
    -0.5103545084416512,
    15.486143200202415
   ],
   "vs_sdps": "-",
   "vs_rs": "+",
   "p_sdps": 0.028329507042979894,
   "p_rs": 0.008676465600728989
  },
  "pendigits": {
   "fstar": -0.608750095143008,
   "dmep": [
    -0.5801283663232266,
    0.02236085313909845,
    -0.608750095143008,
    4.701720631855932
   ],
   "sdps": [
    -0.5517947249902562,
    0.010239618382805876,
    -0.5706765059310883,
    9.35611683795661
   ],
   "random_search": [
    -0.5211908059424146,
    0.0112952160350357,
    -0.5411162891761948,
    14.383453883489567
   ],
   "vs_sdps": "+",
   "vs_rs": "+",
   "p_sdps": 5.3066760301589966e-05,
   "p_rs": 2.7939677238464355e-08
  }
 },
 "ablation": {
  "dmep_no_sa": {
   "n": 15,
   "f_wtl": [
    0,
    15,
    0
   ],
   "ari_wtl": [
    0,
    15,
    0
   ],
   "mean_gap": 3.2800839405799644,
   "mean_ari": 0.6129372784789998,
   "mean_ari_dmep": 0.6170206304075079,
   "per_dataset_ari": {
    "iris": 0.5681159420289855,
    "wine": 0.45356971295105997,
    "seeds": 0.4807357796386379,
    "blobs_convex": 1.0,
    "blobs_hard": 0.8198881068399206,
    "blobs_mild": 1.0,
    "circles": 1.0,
    "circles_noisy": 0.18217894652501798,
    "moons": 1.0,
    "moons_noisy": 0.6521723485488611,
    "spirals": 0.7050239987663285,
    "breast_cancer": 0.16148655277969937,
    "banknote": 0.23884059214799333,
    "digits": 0.578820598477644,
    "pendigits": 0.353226598480849
   }
  },
  "dmep_blind_move": {
   "n": 15,
   "f_wtl": [
    3,
    12,
    0
   ],
   "ari_wtl": [
    1,
    14,
    0
   ],
   "mean_gap": 2.353780456636534,
   "mean_ari": 0.6000455070689229,
   "mean_ari_dmep": 0.6170206304075079,
   "per_dataset_ari": {
    "iris": 0.5681159420289855,
    "wine": 0.45356971295105997,
    "seeds": 0.4807357796386379,
    "blobs_convex": 1.0,
    "blobs_hard": 0.8198881068399206,
    "blobs_mild": 1.0,
    "circles": 1.0,
    "circles_noisy": 0.1820087148786226,
    "moons": 1.0,
    "moons_noisy": 0.6521723485488611,
    "spirals": 0.7050239987663285,
    "breast_cancer": 0.16148655277969937,
    "banknote": 0.04412306846645456,
    "digits": 0.5601621588399937,
    "pendigits": 0.3733962222952789
   }
  },
  "dmep_blind_birth": {
   "n": 15,
   "f_wtl": [
    1,
    14,
    0
   ],
   "ari_wtl": [
    0,
    15,
    0
   ],
   "mean_gap": 3.3001465540814885,
   "mean_ari": 0.6147414525437582,
   "mean_ari_dmep": 0.6170206304075079,
   "per_dataset_ari": {
    "iris": 0.5681159420289855,
    "wine": 0.45356971295105997,
    "seeds": 0.4807357796386379,
    "blobs_convex": 1.0,
    "blobs_hard": 0.8198881068399206,
    "blobs_mild": 1.0,
    "circles": 1.0,
    "circles_noisy": 0.18315877067270067,
    "moons": 1.0,
    "moons_noisy": 0.6521723485488611,
    "spirals": 0.7050239987663285,
    "breast_cancer": 0.16148655277969937,
    "banknote": 0.2675241899054061,
    "digits": 0.599819376498869,
    "pendigits": 0.32962700952590396
   }
  },
  "dmep_no_struct": {
   "n": 15,
   "f_wtl": [
    7,
    8,
    0
   ],
   "ari_wtl": [
    3,
    12,
    0
   ],
   "mean_gap": 7.91484812211931,
   "mean_ari": 0.5941123736569992,
   "mean_ari_dmep": 0.6170206304075079,
   "per_dataset_ari": {
    "iris": 0.5681159420289855,
    "wine": 0.45356971295105997,
    "seeds": 0.4807357796386379,
    "blobs_convex": 0.9596793763961027,
    "blobs_hard": 0.8198881068399206,
    "blobs_mild": 0.9603739746589866,
    "circles": 1.0,
    "circles_noisy": 0.2011159770857076,
    "moons": 1.0,
    "moons_noisy": 0.6521723485488611,
    "spirals": 0.6176353722009613,
    "breast_cancer": 0.16148655277969937,
    "banknote": 0.3059009246044855,
    "digits": 0.45874778802123695,
    "pendigits": 0.2722637491003426
   }
  },
  "dmep_all_points": {
   "n": 14,
   "f_wtl": [
    0,
    2,
    12
   ],
   "ari_wtl": [
    4,
    9,
    1
   ],
   "mean_gap": 0.036399155408462246,
   "mean_ari": 0.6363591816596974,
   "mean_ari_dmep": 0.6354604910412911,
   "per_dataset_ari": {
    "iris": 0.5681159420289855,
    "wine": 0.4463801265286848,
    "seeds": 0.46488234966056063,
    "blobs_convex": 1.0,
    "blobs_hard": 1.0,
    "blobs_mild": 1.0,
    "circles": 1.0,
    "circles_noisy": 0.17233664284368166,
    "moons": 1.0,
    "moons_noisy": 0.6392837838567228,
    "spirals": 0.7050239987663285,
    "breast_cancer": 0.08485332809252479,
    "banknote": 0.21688778025781658,
    "digits": 0.6112645912004583
   }
  },
  "dmep_no_filter": {
   "n": 15,
   "f_wtl": [
    2,
    4,
    9
   ],
   "ari_wtl": [
    5,
    8,
    2
   ],
   "mean_gap": -1.6715622496056588,
   "mean_ari": 0.5559556699010645,
   "mean_ari_dmep": 0.6170206304075079,
   "per_dataset_ari": {
    "iris": 0.5681159420289855,
    "wine": 0.4463801265286848,
    "seeds": 0.48825419277637466,
    "blobs_convex": 1.0,
    "blobs_hard": 1.0,
    "blobs_mild": 1.0,
    "circles": 1.0,
    "circles_noisy": 0.18060483023358226,
    "moons": 1.0,
    "moons_noisy": 0.6457120134407996,
    "spirals": 0.7050239987663285,
    "breast_cancer": 0.012239093455411533,
    "banknote": 0.2358135324644037,
    "digits": 0.0001440725504890678,
    "pendigits": 0.05704724627090737
   }
  },
  "dmep_gap": 3.152172021884516
 },
 "sens": {
  "dmep_K5": {
   "iris": 0.5681159420289855,
   "wine": 0.4610041624800529,
   "seeds": 0.48642834086234665,
   "blobs_convex": 1.0,
   "blobs_hard": 0.8198881068399206,
   "blobs_mild": 1.0,
   "circles": 1.0,
   "circles_noisy": 0.23701579865557676,
   "moons": 0.8599040038996969,
   "moons_noisy": 0.6651885133790093,
   "spirals": 0.5707556074941711,
   "breast_cancer": 0.21377474789569256,
   "banknote": 0.18882337528370174,
   "digits": 0.654560982629366,
   "pendigits": 0.36139638100379257
  },
  "dmep": {
   "iris": 0.5681159420289855,
   "wine": 0.45356971295105997,
   "seeds": 0.4807357796386379,
   "blobs_convex": 1.0,
   "blobs_hard": 0.8198881068399206,
   "blobs_mild": 1.0,
   "circles": 1.0,
   "circles_noisy": 0.18315877067270067,
   "moons": 1.0,
   "moons_noisy": 0.6521723485488611,
   "spirals": 0.7050239987663285,
   "breast_cancer": 0.16148655277969937,
   "banknote": 0.23035879699228956,
   "digits": 0.6419368653595914,
   "pendigits": 0.35886258153454326
  },
  "dmep_K15": {
   "iris": 0.5681159420289855,
   "wine": 0.47659247903522245,
   "seeds": 0.5026777674814762,
   "blobs_convex": 1.0,
   "blobs_hard": 0.8198881068399206,
   "blobs_mild": 1.0,
   "circles": 1.0,
   "circles_noisy": 0.18649136213413603,
   "moons": 1.0,
   "moons_noisy": 0.6982956482447912,
   "spirals": 0.24259255808285046,
   "breast_cancer": 0.217672357724458,
   "banknote": 0.3767693239773192,
   "digits": 0.5734193503583884,
   "pendigits": 0.2723047796656173
  },
  "dmep_K20": {
   "iris": 0.5681159420289855,
   "wine": 0.4610041624800529,
   "seeds": 0.5026777674814762,
   "blobs_convex": 1.0,
   "blobs_hard": 0.8198881068399206,
   "blobs_mild": 1.0,
   "circles": 0.7499499106556534,
   "circles_noisy": 0.17938217463430112,
   "moons": 1.0,
   "moons_noisy": 0.6521714098453353,
   "spirals": 0.22259524333191694,
   "breast_cancer": 0.2255325967031761,
   "banknote": 0.32392336318235976,
   "digits": 0.4668157789412922,
   "pendigits": 0.2617207673377844
  },
  "dmep_p1": {
   "iris": 0.5681159420289855,
   "wine": 0.43943910439476336,
   "seeds": 0.49685887767860626,
   "blobs_convex": 1.0,
   "blobs_hard": 0.8198881068399206,
   "blobs_mild": 1.0,
   "circles": 1.0,
   "circles_noisy": 0.15863187319139171,
   "moons": 1.0,
   "moons_noisy": 0.5002625381441754,
   "spirals": 0.5175088901666887,
   "breast_cancer": 0.35382896357527066,
   "banknote": 0.10414365696942653,
   "digits": 0.602698559463799,
   "pendigits": 0.2598282547277971
  }
 },
 "sens_wtl": {
  "dmep_K5": [
   "-",
   "-",
   "-",
   "+",
   "-",
   "+",
   "=",
   "=",
   "=",
   "=",
   "=",
   "=",
   "=",
   "=",
   "="
  ],
  "dmep_K15": [
   "-",
   "-",
   "-",
   "+",
   "-",
   "=",
   "=",
   "=",
   "=",
   "=",
   "=",
   "=",
   "=",
   "=",
   "="
  ],
  "dmep_K20": [
   "-",
   "-",
   "+",
   "+",
   "-",
   "+",
   "=",
   "=",
   "=",
   "=",
   "=",
   "=",
   "=",
   "=",
   "="
  ],
  "dmep_p1": [
   "-",
   "-",
   "+",
   "+",
   "+",
   "+",
   "+",
   "=",
   "=",
   "=",
   "=",
   "=",
   "=",
   "=",
   "="
  ]
 },
 "misspec": {
  "iris": {
   "f_free": -0.90526559737606,
   "f_true": -0.8294798554850772,
   "ari_free": 0.5681159420289855,
   "ari_true": 0.5149369402475278,
   "objective_prefers_free": true,
   "spearman_f_ari": -0.4759053488184598
  },
  "wine": {
   "f_free": -0.6351926778974409,
   "f_true": -0.5674274274454884,
   "ari_free": 0.45356971295105997,
   "ari_true": 0.41682220292523986,
   "objective_prefers_free": true,
   "spearman_f_ari": 0.28003496342185497
  },
  "seeds": {
   "f_free": -0.6742348017369069,
   "f_true": -0.6072054648239735,
   "ari_free": 0.4807357796386379,
   "ari_true": 0.7740861281941707,
   "objective_prefers_free": true,
   "spearman_f_ari": 0.6333968466251932
  },
  "blobs_convex": {
   "f_free": -0.9529834680952173,
   "f_true": -0.9529834680952173,
   "ari_free": 1.0,
   "ari_true": 1.0,
   "objective_prefers_free": false,
   "spearman_f_ari": -0.45365716738687767
  },
  "blobs_hard": {
   "f_free": -0.8671467347684853,
   "f_true": -0.7798951582504609,
   "ari_free": 0.8198881068399206,
   "ari_true": 0.7740464462493084,
   "objective_prefers_free": true,
   "spearman_f_ari": -0.8998732696284242
  },
  "blobs_mild": {
   "f_free": -0.976506538265984,
   "f_true": -0.976506538265984,
   "ari_free": 1.0,
   "ari_true": 1.0,
   "objective_prefers_free": false,
   "spearman_f_ari": -0.49936437865235767
  },
  "circles": {
   "f_free": -0.849050595887255,
   "f_true": -0.849050595887255,
   "ari_free": 1.0,
   "ari_true": 1.0,
   "objective_prefers_free": false,
   "spearman_f_ari": -0.4458157097577594
  },
  "circles_noisy": {
   "f_free": -0.6430898182217749,
   "f_true": -0.5665331073552013,
   "ari_free": 0.18315877067270067,
   "ari_true": 0.17867614366216936,
   "objective_prefers_free": true,
   "spearman_f_ari": 0.2351304231101138
  },
  "moons": {
   "f_free": -0.8903338563952644,
   "f_true": -0.8903338563952644,
   "ari_free": 1.0,
   "ari_true": 1.0,
   "objective_prefers_free": false,
   "spearman_f_ari": -0.3763789545425773
  },
  "moons_noisy": {
   "f_free": -0.6515209441092291,
   "f_true": -0.6515209441092291,
   "ari_free": 0.6521723485488611,
   "ari_true": 0.6521723485488611,
   "objective_prefers_free": false,
   "spearman_f_ari": -0.07079071524669564
  },
  "spirals": {
   "f_free": -0.7593713185852629,
   "f_true": -0.7593713185852629,
   "ari_free": 0.7050239987663285,
   "ari_true": 0.7050239987663285,
   "objective_prefers_free": false,
   "spearman_f_ari": -0.6094433304435211
  },
  "breast_cancer": {
   "f_free": -0.6369230514605578,
   "f_true": -0.6369230514605578,
   "ari_free": 0.16148655277969937,
   "ari_true": 0.16148655277969937,
   "objective_prefers_free": false,
   "spearman_f_ari": 0.8170606280457451
  },
  "banknote": {
   "f_free": -0.6182824410768699,
   "f_true": -0.7325507674373091,
   "ari_free": 0.23035879699228956,
   "ari_true": 0.007960571642203255,
   "objective_prefers_free": false,
   "spearman_f_ari": 0.69364377181711
  },
  "digits": {
   "f_free": -0.454984247003532,
   "f_true": -0.44184749067536844,
   "ari_free": 0.6419368653595914,
   "ari_true": 0.6610348040151213,
   "objective_prefers_free": true,
   "spearman_f_ari": 0.38503178599562204
  },
  "pendigits": {
   "f_free": -0.5848596154829758,
   "f_true": -0.5596466546886554,
   "ari_free": 0.35886258153454326,
   "ari_true": 0.5409351760630787,
   "objective_prefers_free": true,
   "spearman_f_ari": -0.32969259242760873
  }
 },
 "scaling": {
  "slope": {
   "dmep": 1.1801682096520487,
   "sdps": 1.0933865546901822,
   "kmeanspp_true_k": 1.0356994547096674,
   "woa_true_k": 0.9997308135715113,
   "fasterpam_true_k": 2.223964950823748,
   "dpc_true_k": 1.826526068247547,
   "spectral_true_k": 1.7273213817566329,
   "hdbscan": 2.0876302602441505
  },
  "by": {
   "dmep@2000": [
    [
     1.2326821299993753,
     5.3671875,
     0.05002090247849078
    ],
    [
     0.9481079750003119,
     5.3671875,
     0.05906045409051082
    ],
    [
     0.9715240059995267,
     5.21484375,
     0.07727876322877995
    ]
   ],
   "sdps@2000": [
    [
     1.3176567980008258,
     5.34765625,
     0.06967460522423605
    ],
    [
     1.2736297299998114,
     5.3671875,
     0.0655951386118847
    ],
    [
     1.336108671999682,
     5.30078125,
     0.06443364430263569
    ]
   ],
   "kmeanspp_true_k@2000": [
    [
     0.06798664099915186,
     2.98046875,
     0.062159811608484584
    ],
    [
     0.06540733499969065,
     2.84765625,
     0.042380235321279554
    ],
    [
     0.06743996300065191,
     2.9375,
     0.1028315224825394
    ]
   ],
   "woa_true_k@2000": [
    [
     1.1865670709994447,
     1.55859375,
     0.01753772466360515
    ],
    [
     1.173304078000001,
     1.6640625,
     0.0012707223668690507
    ],
    [
     0.9538192460004211,
     1.6640625,
     0.04995604703976238
    ]
   ],
   "fasterpam_true_k@2000": [
    [
     0.12350891599999159,
     48.2421875,
     0.04879170585884356
    ],
    [
     0.12034414200024912,
     48.30859375,
     0.04879170585884356
    ],
    [
     0.1364854130006279,
     48.12890625,
     0.04879170585884356
    ]
   ],
   "dpc_true_k@2000": [
    [
     0.2206978070007608,
     95.23046875,
     0.02197010521057119
    ]
   ],
   "hdbscan@2000": [
    [
     0.33440948399947956,
     2.95703125,
     0.04365697948915645
    ]
   ],
   "spectral_true_k@2000": [
    [
     0.14654363000045123,
     5.90625,
     0.02458569150515358
    ],
    [
     0.13781064099930518,
     6.08203125,
     0.012593747779943161
    ],
    [
     0.12445480599853909,
     5.98828125,
     0.005354229915640962
    ]
   ],
   "dmep@5000": [
    [
     2.908127595001133,
     14.2109375,
     0.04697145241345082
    ],
    [
     2.814972890999343,
     14.3203125,
     0.05554016178343933
    ],
    [
     3.173543711000093,
     14.390625,
     0.050863894573409146
    ]
   ],
   "sdps@5000": [
    [
     3.839434284998788,
     14.1015625,
     0.05351339542299515
    ],
    [
     2.9446319569997286,
     14.35546875,
     0.05035429567763775
    ],
    [
     2.7458686779991694,
     14.1484375,
     0.05178760472942137
    ]
   ],
   "kmeanspp_true_k@5000": [
    [
     0.11556111900063115,
     6.83203125,
     0.06766949960443626
    ],
    [
     0.13617524499932188,
     7.0234375,
     0.05543980956755379
    ],
    [
     0.12286010999923747,
     7.1015625,
     0.03520803342296595
    ]
   ],
   "woa_true_k@5000": [
    [
     2.034432143000231,
     4.4296875,
     0.005354077123462606
    ],
    [
     1.9950224790009088,
     4.7109375,
     0.019828439354136505
    ],
    [
     2.048656632001439,
     4.70703125,
     0.06795934736143809
    ]
   ],
   "fasterpam_true_k@5000": [
    [
     0.8267496089993074,
     155.171875,
     0.04491166064359567
    ],
    [
     1.2986646800000017,
     154.22265625,
     0.04491166064359567
    ],
    [
     1.0785402749988862,
     154.39453125,
     0.04491166064359567
    ]
   ],
   "dpc_true_k@5000": [
    [
     0.8737624440000218,
     105.69140625,
     0.02908945802058456
    ]
   ],
   "hdbscan@5000": [
    [
     1.9649098549998598,
     9.89453125,
     0.046071382179299375
    ]
   ],
   "spectral_true_k@5000": [
    [
     0.5310269050005445,
     13.109375,
     0.02555798914790794
    ],
    [
     0.4156290249993617,
     13.0703125,
     0.04025794612628243
    ],
    [
     0.5254451239998161,
     13.15625,
     0.013877790876266468
    ]
   ],
   "dmep@10000": [
    [
     5.250483380999867,
     32.796875,
     0.04833309600767387
    ],
    [
     5.5454778719995375,
     32.8671875,
     0.04359166886372361
    ],
    [
     5.366914488000475,
     32.796875,
     0.05164698557789584
    ]
   ],
   "sdps@10000": [
    [
     5.6979083370006265,
     32.82421875,
     0.05921692927904719
    ],
    [
     5.10322744899895,
     32.8046875,
     0.04964139618685084
    ],
    [
     5.395128353000473,
     32.71875,
     0.05432891904721218
    ]
   ],
   "kmeanspp_true_k@10000": [
    [
     0.2236928300008003,
     12.95703125,
     0.052507957776198044
    ],
    [
     0.27995395400103007,
     13.28125,
     0.08021225559632088
    ],
    [
     0.22805506300028355,
     13.07421875,
     0.062499576924388116
    ]
   ],
   "woa_true_k@10000": [
    [
     4.815312802000335,
     8.67578125,
     0.028424320966929824
    ],
    [
     5.454970942999353,
     8.51171875,
     0.05153401909981872
    ],
    [
     6.941795951999666,
     8.6328125,
     0.05674695172474339
    ]
   ],
   "fasterpam_true_k@10000": [
    [
     4.372634835999634,
     484.5390625,
     0.05446467449589209
    ],
    [
     3.8418588880012976,
     484.859375,
     0.05446467449589209
    ],
    [
     5.3627506570010155,
     485.0546875,
     0.05446467449589209
    ]
   ],
   "dpc_true_k@10000": [
    [
     3.4542100110011233,
     218.52734375,
     -0.004019086211491966
    ]
   ],
   "hdbscan@10000": [
    [
     8.268121142000382,
     38.39453125,
     0.04987631020784806
    ]
   ],
   "spectral_true_k@10000": [
    [
     3.210624867999286,
     29.5390625,
     -0.014491380846423929
    ],
    [
     2.495594373000131,
     29.8125,
     0.019514665917533446
    ],
    [
     2.4110234170002514,
     29.73828125,
     0.04853991297774368
    ]
   ],
   "dmep@20000": [
    [
     15.639737055998921,
     74.1640625,
     0.03881094189299145
    ],
    [
     15.113216358999125,
     74.0625,
     0.044018410960825274
    ],
    [
     15.606700083999385,
     74.3046875,
     0.029929304351716507
    ]
   ],
   "sdps@20000": [
    [
     13.25255230500079,
     74.1328125,
     0.04439749052385741
    ],
    [
     13.807501667000906,
     74.09765625,
     0.050122150530205994
    ],
    [
     13.399106533999657,
     74.5,
     0.05023383045120589
    ]
   ],
   "kmeanspp_true_k@20000": [
    [
     0.6174126650003018,
     26.0703125,
     0.04535611899177617
    ],
    [
     0.6113539109992416,
     26.015625,
     0.07957207449688813
    ],
    [
     0.5249342499992053,
     26.03125,
     0.07064483278678681
    ]
   ],
   "woa_true_k@20000": [
    [
     12.484933027999432,
     17.16015625,
     0.015281009948005589
    ],
    [
     11.745093696999902,
     16.9453125,
     0.013483139348228312
    ],
    [
     11.859283903999312,
     16.953125,
     -0.003678500811761713
    ]
   ],
   "dpc_true_k@20000": [
    [
     13.296538562999558,
     328.9453125,
     0.0033646528748329093
    ]
   ],
   "hdbscan@20000": [
    [
     37.06155966000006,
     138.28125,
     0.05020217438445279
    ]
   ],
   "spectral_true_k@20000": [
    [
     5.877844066999387,
     69.96484375,
     0.12039320635947967
    ],
    [
     9.37994699200135,
     72.76171875,
     0.061665072693906434
    ],
    [
     6.6049583300009544,
     69.91015625,
     0.05338125169682498
    ]
   ],
   "dmep@50000": [
    [
     44.72768909200022,
     184.953125,
     0.061845282579209335
    ],
    [
     41.92812099099865,
     184.41015625,
     0.06326509876448096
    ],
    [
     42.5602072340007,
     185.703125,
     0.06326509876448096
    ]
   ],
   "sdps@50000": [
    [
     46.17197727600069,
     184.31640625,
     0.057662442970525946
    ],
    [
     44.50350898900069,
     184.46875,
     0.0615101722024786
    ],
    [
     41.5499456510006,
     185.08984375,
     0.05657167477856254
    ]
   ],
   "kmeanspp_true_k@50000": [
    [
     1.9829104119999101,
     63.33984375,
     0.07211953501319797
    ],
    [
     1.7586609609988955,
     63.1875,
     0.07626819581065007
    ],
    [
     1.5510789479994855,
     63.21875,
     0.08308514158145934
    ]
   ],
   "woa_true_k@50000": [
    [
     29.743546550000246,
     42.0078125,
     0.04969129467205455
    ],
    [
     24.915239443000246,
     42.1171875,
     0.0069914713758901
    ],
    [
     23.734647049999694,
     42.29296875,
     0.0506804951054992
    ]
   ],
   "dpc_true_k@50000": [
    [
     72.7058181579996,
     690.30078125,
     -0.009408207562574777
    ]
   ],
   "hdbscan@50000": [
    [
     272.0230856300004,
     804.015625,
     0.049740276664244534
    ]
   ]
  }
 },
 "speed": {
  "iris": {
   "same_start": 30,
   "reach_dmep": 30,
   "reach_sdps": 27,
   "evals_dmep": 270.0,
   "evals_sdps": 300.0
  },
  "wine": {
   "same_start": 30,
   "reach_dmep": 30,
   "reach_sdps": 29,
   "evals_dmep": 255.0,
   "evals_sdps": 180.0
  },
  "seeds": {
   "same_start": 30,
   "reach_dmep": 30,
   "reach_sdps": 28,
   "evals_dmep": 300.0,
   "evals_sdps": 270.0
  },
  "blobs_convex": {
   "same_start": 30,
   "reach_dmep": 30,
   "reach_sdps": 30,
   "evals_dmep": 180.0,
   "evals_sdps": 540.0
  },
  "blobs_hard": {
   "same_start": 30,
   "reach_dmep": 30,
   "reach_sdps": 30,
   "evals_dmep": 225.0,
   "evals_sdps": 150.0
  },
  "blobs_mild": {
   "same_start": 30,
   "reach_dmep": 30,
   "reach_sdps": 29,
   "evals_dmep": 180.0,
   "evals_sdps": 540.0
  },
  "circles": {
   "same_start": 30,
   "reach_dmep": 29,
   "reach_sdps": 30,
   "evals_dmep": 420.0,
   "evals_sdps": 210.0
  },
  "circles_noisy": {
   "same_start": 30,
   "reach_dmep": 30,
   "reach_sdps": 29,
   "evals_dmep": 315.0,
   "evals_sdps": 210.0
  },
  "moons": {
   "same_start": 30,
   "reach_dmep": 30,
   "reach_sdps": 30,
   "evals_dmep": 375.0,
   "evals_sdps": 285.0
  },
  "moons_noisy": {
   "same_start": 30,
   "reach_dmep": 29,
   "reach_sdps": 29,
   "evals_dmep": 270.0,
   "evals_sdps": 360.0
  },
  "spirals": {
   "same_start": 30,
   "reach_dmep": 23,
   "reach_sdps": 28,
   "evals_dmep": 540.0,
   "evals_sdps": 315.0
  },
  "breast_cancer": {
   "same_start": 30,
   "reach_dmep": 30,
   "reach_sdps": 28,
   "evals_dmep": 240.0,
   "evals_sdps": 150.0
  },
  "banknote": {
   "same_start": 30,
   "reach_dmep": 6,
   "reach_sdps": 19,
   "evals_dmep": 975.0,
   "evals_sdps": 180.0
  },
  "digits": {
   "same_start": 30,
   "reach_dmep": 20,
   "reach_sdps": 20,
   "evals_dmep": 735.0,
   "evals_sdps": 300.0
  },
  "pendigits": {
   "same_start": 30,
   "reach_dmep": 30,
   "reach_sdps": 30,
   "evals_dmep": 345.0,
   "evals_sdps": 270.0
  }
 },
 "components_solved": [
  "blobs_convex",
  "blobs_hard",
  "blobs_mild",
  "circles",
  "moons"
 ]
}
```
