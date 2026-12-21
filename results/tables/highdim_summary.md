```json
{
 "sets": [
  "moons_d10",
  "moons_d50",
  "moons_d100",
  "moons_d200",
  "circles_d10",
  "circles_d50",
  "circles_d100",
  "circles_d200",
  "blobs_d10",
  "blobs_d50",
  "blobs_d100",
  "blobs_d200"
 ],
 "n_records": 4368,
 "ari_free": {
  "cmp": {
   "sdps": {
    "circles_d50": "=",
    "moons_d50": "=",
    "circles_d100": "=",
    "blobs_d100": "=",
    "blobs_d200": "=",
    "circles_d200": "=",
    "blobs_d10": "=",
    "blobs_d50": "=",
    "moons_d10": "=",
    "moons_d100": "=",
    "moons_d200": "=",
    "circles_d10": "="
   },
   "random_search": {
    "circles_d200": "+",
    "moons_d50": "+",
    "circles_d50": "=",
    "circles_d100": "=",
    "moons_d10": "=",
    "moons_d100": "=",
    "moons_d200": "=",
    "circles_d10": "=",
    "blobs_d10": "=",
    "blobs_d50": "=",
    "blobs_d100": "=",
    "blobs_d200": "="
   },
   "dynmsc_geo": {
    "moons_d50": "+",
    "circles_d50": "+",
    "circles_d200": "-",
    "circles_d100": "=",
    "moons_d10": "=",
    "moons_d100": "=",
    "moons_d200": "=",
    "circles_d10": "=",
    "blobs_d10": "=",
    "blobs_d50": "=",
    "blobs_d100": "=",
    "blobs_d200": "="
   },
   "kmeanspp_ksel": {
    "moons_d10": "+",
    "moons_d100": "+",
    "moons_d200": "+",
    "moons_d50": "+",
    "circles_d50": "+",
    "circles_d100": "+",
    "circles_d200": "+",
    "circles_d10": "+",
    "blobs_d10": "=",
    "blobs_d50": "=",
    "blobs_d100": "=",
    "blobs_d200": "="
   },
   "woa_ksel": {
    "circles_d200": "+",
    "circles_d100": "+",
    "moons_d100": "+",
    "circles_d50": "+",
    "circles_d10": "+",
    "moons_d10": "+",
    "moons_d50": "+",
    "moons_d200": "+",
    "blobs_d10": "=",
    "blobs_d50": "=",
    "blobs_d100": "=",
    "blobs_d200": "="
   },
   "dynmsc_euclid": {
    "moons_d10": "+",
    "moons_d100": "+",
    "moons_d200": "+",
    "moons_d50": "+",
    "circles_d10": "+",
    "circles_d100": "+",
    "circles_d50": "+",
    "circles_d200": "+",
    "blobs_d10": "=",
    "blobs_d50": "=",
    "blobs_d100": "=",
    "blobs_d200": "="
   },
   "dbscan": {
    "moons_d10": "+",
    "moons_d100": "+",
    "moons_d200": "+",
    "blobs_d10": "+",
    "blobs_d50": "+",
    "moons_d50": "+",
    "circles_d50": "+",
    "circles_d100": "+",
    "circles_d200": "+",
    "circles_d10": "=",
    "blobs_d100": "=",
    "blobs_d200": "="
   },
   "hdbscan": {
    "moons_d100": "+",
    "moons_d200": "+",
    "circles_d10": "+",
    "moons_d50": "+",
    "circles_d50": "+",
    "circles_d100": "=",
    "circles_d200": "=",
    "moons_d10": "=",
    "blobs_d10": "=",
    "blobs_d50": "=",
    "blobs_d100": "=",
    "blobs_d200": "="
   }
  },
  "medians": {
   "moons_d10": {
    "dmep": 1.0,
    "sdps": 1.0,
    "random_search": 1.0,
    "dynmsc_geo": 1.0,
    "kmeanspp_ksel": 0.5121677106425516,
    "woa_ksel": 0.5078869095935052,
    "dynmsc_euclid": 0.5266021301538992,
    "dbscan": 0.9960119920959685,
    "hdbscan": 1.0
   },
   "moons_d50": {
    "dmep": 0.9721681457465365,
    "sdps": 0.9721681457465365,
    "random_search": 0.9486246079456564,
    "dynmsc_geo": 0.968224200535676,
    "kmeanspp_ksel": 0.5121677106425516,
    "woa_ksel": 0.46188903694169503,
    "dynmsc_euclid": 0.5382940555768307,
    "dbscan": 0.0,
    "hdbscan": 0.8541984260396194
   },
   "moons_d100": {
    "dmep": 1.0,
    "sdps": 1.0,
    "random_search": 1.0,
    "dynmsc_geo": 1.0,
    "kmeanspp_ksel": 0.5036031082019915,
    "woa_ksel": 0.48951070290410886,
    "dynmsc_euclid": 0.5121676871796763,
    "dbscan": 0.0,
    "hdbscan": 0.9025854743395852
   },
   "moons_d200": {
    "dmep": 1.0,
    "sdps": 1.0,
    "random_search": 1.0,
    "dynmsc_geo": 1.0,
    "kmeanspp_ksel": 0.5179174425985179,
    "woa_ksel": 0.5036279545354825,
    "dynmsc_euclid": 0.5382938483180576,
    "dbscan": 0.0,
    "hdbscan": 0.8743274525529531
   },
   "circles_d10": {
    "dmep": 1.0,
    "sdps": 1.0,
    "random_search": 1.0,
    "dynmsc_geo": 1.0,
    "kmeanspp_ksel": 0.15516116660784549,
    "woa_ksel": -0.0006427487002727112,
    "dynmsc_euclid": 0.1848409244564907,
    "dbscan": 1.0,
    "hdbscan": 0.998001996003992
   },
   "circles_d50": {
    "dmep": 0.24744052504802183,
    "sdps": 0.24744052504802183,
    "random_search": 0.25953675874170956,
    "dynmsc_geo": 0.22983752698667614,
    "kmeanspp_ksel": -0.001142359415546785,
    "woa_ksel": -0.0008512329268029703,
    "dynmsc_euclid": -0.00048568341276202453,
    "dbscan": 0.0,
    "hdbscan": 0.21320417797646082
   },
   "circles_d100": {
    "dmep": 0.19221597638378507,
    "sdps": 0.1860721128964418,
    "random_search": 0.23272724983181145,
    "dynmsc_geo": 0.18780344292609014,
    "kmeanspp_ksel": -0.0009659318288842226,
    "woa_ksel": -0.0009658676386906173,
    "dynmsc_euclid": -0.000901803516853355,
    "dbscan": 0.0,
    "hdbscan": 0.19982868632788908
   },
   "circles_d200": {
    "dmep": 0.16912692828494896,
    "sdps": 0.07985430348924628,
    "random_search": 0.04709136581503036,
    "dynmsc_geo": 0.21710393111127924,
    "kmeanspp_ksel": -0.0009378756913586731,
    "woa_ksel": -0.0009017874703397516,
    "dynmsc_euclid": -0.000314064600370892,
    "dbscan": 0.0,
    "hdbscan": 0.15337286018371546
   },
   "blobs_d10": {
    "dmep": 1.0,
    "sdps": 1.0,
    "random_search": 1.0,
    "dynmsc_geo": 1.0,
    "kmeanspp_ksel": 1.0,
    "woa_ksel": 1.0,
    "dynmsc_euclid": 1.0,
    "dbscan": 0.9724875349678348,
    "hdbscan": 1.0
   },
   "blobs_d50": {
    "dmep": 1.0,
    "sdps": 1.0,
    "random_search": 1.0,
    "dynmsc_geo": 1.0,
    "kmeanspp_ksel": 1.0,
    "woa_ksel": 1.0,
    "dynmsc_euclid": 1.0,
    "dbscan": 0.9925100149944852,
    "hdbscan": 1.0
   },
   "blobs_d100": {
    "dmep": 1.0,
    "sdps": 1.0,
    "random_search": 1.0,
    "dynmsc_geo": 1.0,
    "kmeanspp_ksel": 1.0,
    "woa_ksel": 1.0,
    "dynmsc_euclid": 1.0,
    "dbscan": 1.0,
    "hdbscan": 1.0
   },
   "blobs_d200": {
    "dmep": 1.0,
    "sdps": 1.0,
    "random_search": 1.0,
    "dynmsc_geo": 1.0,
    "kmeanspp_ksel": 1.0,
    "woa_ksel": 1.0,
    "dynmsc_euclid": 1.0,
    "dbscan": 1.0,
    "hdbscan": 1.0
   }
  },
  "ranks": {
   "dmep": 3.25,
   "sdps": 3.5833333333333335,
   "random_search": 3.4166666666666665,
   "dynmsc_geo": 3.5,
   "kmeanspp_ksel": 6.916666666666667,
   "woa_ksel": 7.083333333333333,
   "dynmsc_euclid": 6.0,
   "dbscan": 6.833333333333333,
   "hdbscan": 4.416666666666667
  },
  "friedman_p": 8.468378792243097e-09,
  "nemenyi_cd": 3.468141433102174,
  "beyond_cd_of_ref": [
   "kmeanspp_ksel",
   "woa_ksel",
   "dbscan"
  ],
  "complete": [
   "moons_d10",
   "moons_d50",
   "moons_d100",
   "moons_d200",
   "circles_d10",
   "circles_d50",
   "circles_d100",
   "circles_d200",
   "blobs_d10",
   "blobs_d50",
   "blobs_d100",
   "blobs_d200"
  ]
 },
 "ari_truek": {
  "cmp": {
   "kmeanspp_true_k": {
    "moons_d10": "+",
    "moons_d50": "+",
    "moons_d100": "+",
    "moons_d200": "+",
    "circles_d10": "+",
    "circles_d100": "+",
    "circles_d50": "+",
    "circles_d200": "+",
    "blobs_d10": "=",
    "blobs_d50": "=",
    "blobs_d100": "=",
    "blobs_d200": "="
   },
   "fasterpam_true_k": {
    "circles_d10": "+",
    "moons_d200": "+",
    "moons_d10": "+",
    "moons_d100": "+",
    "circles_d100": "+",
    "moons_d50": "+",
    "circles_d50": "+",
    "circles_d200": "+",
    "blobs_d10": "=",
    "blobs_d50": "=",
    "blobs_d100": "=",
    "blobs_d200": "="
   },
   "dpc_true_k": {
    "moons_d100": "+",
    "moons_d200": "+",
    "circles_d10": "+",
    "blobs_d200": "+",
    "circles_d50": "+",
    "circles_d100": "+",
    "circles_d200": "+",
    "moons_d10": "=",
    "moons_d50": "=",
    "blobs_d10": "=",
    "blobs_d50": "=",
    "blobs_d100": "="
   },
   "woa_true_k": {
    "moons_d50": "+",
    "circles_d200": "+",
    "circles_d100": "+",
    "circles_d50": "+",
    "circles_d10": "+",
    "moons_d100": "+",
    "moons_d10": "+",
    "moons_d200": "+",
    "blobs_d10": "=",
    "blobs_d50": "=",
    "blobs_d100": "=",
    "blobs_d200": "="
   },
   "spectral_true_k": {
    "moons_d50": "-",
    "circles_d50": "-",
    "circles_d100": "-",
    "circles_d200": "-",
    "moons_d10": "=",
    "moons_d100": "=",
    "moons_d200": "=",
    "circles_d10": "=",
    "blobs_d10": "=",
    "blobs_d50": "=",
    "blobs_d100": "=",
    "blobs_d200": "="
   }
  },
  "medians": {
   "moons_d10": {
    "dmep_true_k": 1.0,
    "kmeanspp_true_k": 0.5121677106425516,
    "fasterpam_true_k": 0.5064537855930705,
    "dpc_true_k": 1.0,
    "woa_true_k": 0.5007810743355894,
    "spectral_true_k": 1.0
   },
   "moons_d50": {
    "dmep_true_k": 0.9721681457465365,
    "kmeanspp_true_k": 0.5121677106425516,
    "fasterpam_true_k": 0.44568128035795096,
    "dpc_true_k": 0.9721681457465365,
    "woa_true_k": 0.47975523435504885,
    "spectral_true_k": 1.0
   },
   "moons_d100": {
    "dmep_true_k": 1.0,
    "kmeanspp_true_k": 0.5036031082019915,
    "fasterpam_true_k": 0.5590698599192536,
    "dpc_true_k": 0.7120547809968434,
    "woa_true_k": 0.4909070739989108,
    "spectral_true_k": 1.0
   },
   "moons_d200": {
    "dmep_true_k": 1.0,
    "kmeanspp_true_k": 0.5179174425985179,
    "fasterpam_true_k": 0.42715994719983824,
    "dpc_true_k": 2.4024311738604246e-05,
    "woa_true_k": 0.5222694198697533,
    "spectral_true_k": 1.0
   },
   "circles_d10": {
    "dmep_true_k": 1.0,
    "kmeanspp_true_k": -0.0006775790904229368,
    "fasterpam_true_k": -0.0009652899273186464,
    "dpc_true_k": 0.002369721119734271,
    "woa_true_k": -0.0009377392910373617,
    "spectral_true_k": 1.0
   },
   "circles_d50": {
    "dmep_true_k": 0.24744052504802183,
    "kmeanspp_true_k": -0.0009859719280806104,
    "fasterpam_true_k": -0.000985843545128787,
    "dpc_true_k": 0.0028021458898910977,
    "woa_true_k": -0.0007107487925391746,
    "spectral_true_k": 1.0
   },
   "circles_d100": {
    "dmep_true_k": 0.1860721128964418,
    "kmeanspp_true_k": -0.0009659318288842226,
    "fasterpam_true_k": -0.0009859719280806104,
    "dpc_true_k": -0.0009840461872611037,
    "woa_true_k": -0.0009658676386906173,
    "spectral_true_k": 1.0
   },
   "circles_d200": {
    "dmep_true_k": 0.09660637410671799,
    "kmeanspp_true_k": -0.0009378756913586731,
    "fasterpam_true_k": -0.0006759106289515537,
    "dpc_true_k": 0.012028617162596242,
    "woa_true_k": -0.0008999742205878801,
    "spectral_true_k": 1.0
   },
   "blobs_d10": {
    "dmep_true_k": 1.0,
    "kmeanspp_true_k": 1.0,
    "fasterpam_true_k": 1.0,
    "dpc_true_k": 1.0,
    "woa_true_k": 1.0,
    "spectral_true_k": 1.0
   },
   "blobs_d50": {
    "dmep_true_k": 1.0,
    "kmeanspp_true_k": 1.0,
    "fasterpam_true_k": 1.0,
    "dpc_true_k": 1.0,
    "woa_true_k": 1.0,
    "spectral_true_k": 1.0
   },
   "blobs_d100": {
    "dmep_true_k": 1.0,
    "kmeanspp_true_k": 1.0,
    "fasterpam_true_k": 1.0,
    "dpc_true_k": 1.0,
    "woa_true_k": 1.0,
    "spectral_true_k": 1.0
   },
   "blobs_d200": {
    "dmep_true_k": 1.0,
    "kmeanspp_true_k": 1.0,
    "fasterpam_true_k": 1.0,
    "dpc_true_k": 0.6823499129092787,
    "woa_true_k": 1.0,
    "spectral_true_k": 1.0
   }
  },
  "ranks": {
   "dmep_true_k": 2.375,
   "kmeanspp_true_k": 4.208333333333333,
   "fasterpam_true_k": 4.541666666666667,
   "dpc_true_k": 3.6666666666666665,
   "woa_true_k": 4.208333333333333,
   "spectral_true_k": 2.0
  },
  "friedman_p": 3.240862267437429e-05,
  "nemenyi_cd": 2.176723455104024,
  "beyond_cd_of_ref": [],
  "complete": [
   "moons_d10",
   "moons_d50",
   "moons_d100",
   "moons_d200",
   "circles_d10",
   "circles_d50",
   "circles_d100",
   "circles_d200",
   "blobs_d10",
   "blobs_d50",
   "blobs_d100",
   "blobs_d200"
  ]
 },
 "nmi_free": {
  "cmp": {
   "sdps": {
    "circles_d50": "=",
    "moons_d50": "=",
    "circles_d100": "=",
    "blobs_d100": "=",
    "circles_d200": "=",
    "blobs_d200": "=",
    "blobs_d10": "=",
    "blobs_d50": "=",
    "moons_d10": "=",
    "moons_d100": "=",
    "moons_d200": "=",
    "circles_d10": "="
   },
   "random_search": {
    "circles_d200": "+",
    "moons_d50": "+",
    "circles_d100": "=",
    "circles_d50": "=",
    "moons_d10": "=",
    "moons_d100": "=",
    "moons_d200": "=",
    "circles_d10": "=",
    "blobs_d10": "=",
    "blobs_d50": "=",
    "blobs_d100": "=",
    "blobs_d200": "="
   },
   "dynmsc_geo": {
    "moons_d50": "+",
    "circles_d50": "+",
    "circles_d200": "-",
    "circles_d100": "=",
    "moons_d10": "=",
    "moons_d100": "=",
    "moons_d200": "=",
    "circles_d10": "=",
    "blobs_d10": "=",
    "blobs_d50": "=",
    "blobs_d100": "=",
    "blobs_d200": "="
   },
   "kmeanspp_ksel": {
    "moons_d10": "+",
    "moons_d100": "+",
    "moons_d200": "+",
    "moons_d50": "+",
    "circles_d50": "+",
    "circles_d100": "+",
    "circles_d200": "+",
    "circles_d10": "+",
    "blobs_d10": "=",
    "blobs_d50": "=",
    "blobs_d100": "=",
    "blobs_d200": "="
   },
   "woa_ksel": {
    "circles_d200": "+",
    "circles_d100": "+",
    "moons_d100": "+",
    "circles_d50": "+",
    "circles_d10": "+",
    "moons_d10": "+",
    "moons_d50": "+",
    "moons_d200": "+",
    "blobs_d10": "=",
    "blobs_d50": "=",
    "blobs_d100": "=",
    "blobs_d200": "="
   },
   "dynmsc_euclid": {
    "moons_d10": "+",
    "moons_d100": "+",
    "moons_d50": "+",
    "moons_d200": "+",
    "circles_d100": "+",
    "circles_d50": "+",
    "circles_d10": "+",
    "circles_d200": "+",
    "blobs_d10": "=",
    "blobs_d50": "=",
    "blobs_d100": "=",
    "blobs_d200": "="
   },
   "dbscan": {
    "moons_d10": "+",
    "moons_d100": "+",
    "moons_d200": "+",
    "blobs_d10": "+",
    "blobs_d50": "+",
    "moons_d50": "+",
    "circles_d50": "+",
    "circles_d100": "+",
    "circles_d200": "+",
    "circles_d10": "=",
    "blobs_d100": "=",
    "blobs_d200": "="
   },
   "hdbscan": {
    "moons_d100": "+",
    "moons_d200": "+",
    "circles_d10": "+",
    "moons_d50": "+",
    "circles_d50": "+",
    "circles_d100": "=",
    "circles_d200": "=",
    "moons_d10": "=",
    "blobs_d10": "=",
    "blobs_d50": "=",
    "blobs_d100": "=",
    "blobs_d200": "="
   }
  },
  "medians": {
   "moons_d10": {
    "dmep": 1.0,
    "sdps": 1.0,
    "random_search": 1.0,
    "dynmsc_geo": 1.0,
    "kmeanspp_ksel": 0.4106052913980217,
    "woa_ksel": 0.4266165106184332,
    "dynmsc_euclid": 0.42367599230630365,
    "dbscan": 0.9906820507306496,
    "hdbscan": 1.0
   },
   "moons_d50": {
    "dmep": 0.9467886973518823,
    "sdps": 0.9467886973518823,
    "random_search": 0.9127763297235457,
    "dynmsc_geo": 0.9407271848336156,
    "kmeanspp_ksel": 0.4106052913980217,
    "woa_ksel": 0.3925068675274678,
    "dynmsc_euclid": 0.43487578340456046,
    "dbscan": 0.0,
    "hdbscan": 0.8010052197540117
   },
   "moons_d100": {
    "dmep": 1.0,
    "sdps": 1.0,
    "random_search": 1.0,
    "dynmsc_geo": 1.0,
    "kmeanspp_ksel": 0.40281846903022966,
    "woa_ksel": 0.42775815925987365,
    "dynmsc_euclid": 0.41056174980788124,
    "dbscan": 0.0,
    "hdbscan": 0.8504286023099887
   },
   "moons_d200": {
    "dmep": 1.0,
    "sdps": 1.0,
    "random_search": 1.0,
    "dynmsc_geo": 1.0,
    "kmeanspp_ksel": 0.41577601186240093,
    "woa_ksel": 0.44153243552747895,
    "dynmsc_euclid": 0.4344273113770477,
    "dbscan": 0.0,
    "hdbscan": 0.8202761694343591
   },
   "circles_d10": {
    "dmep": 1.0,
    "sdps": 1.0,
    "random_search": 1.0,
    "dynmsc_geo": 1.0,
    "kmeanspp_ksel": 0.42189004477047254,
    "woa_ksel": 0.0005729478611932628,
    "dynmsc_euclid": 0.43777040091273023,
    "dbscan": 1.0,
    "hdbscan": 0.994823418599759
   },
   "circles_d50": {
    "dmep": 0.34226326054772527,
    "sdps": 0.34226326054772527,
    "random_search": 0.3509979648164759,
    "dynmsc_geo": 0.3293714517518014,
    "kmeanspp_ksel": 0.00016391456635849895,
    "woa_ksel": 0.0003436332200666357,
    "dynmsc_euclid": 0.00037265373877337285,
    "dbscan": 0.0,
    "hdbscan": 0.332006954006871
   },
   "circles_d100": {
    "dmep": 0.300863712885368,
    "sdps": 0.296084423575584,
    "random_search": 0.3315036512955454,
    "dynmsc_geo": 0.29744296433598144,
    "kmeanspp_ksel": 2.5969938683868158e-05,
    "woa_ksel": 2.5972200517731693e-05,
    "dynmsc_euclid": 7.214577140815808e-05,
    "dbscan": 0.0,
    "hdbscan": 0.32917535866852193
   },
   "circles_d200": {
    "dmep": 0.20728232436925415,
    "sdps": 0.07207130286642022,
    "random_search": 0.039647820777075404,
    "dynmsc_geo": 0.3781082726441146,
    "kmeanspp_ksel": 4.617075455442075e-05,
    "woa_ksel": 7.214734306303389e-05,
    "dynmsc_euclid": 0.0004952417316292884,
    "dbscan": 0.0,
    "hdbscan": 0.18623485974690673
   },
   "blobs_d10": {
    "dmep": 1.0,
    "sdps": 1.0,
    "random_search": 1.0,
    "dynmsc_geo": 1.0,
    "kmeanspp_ksel": 1.0,
    "woa_ksel": 1.0,
    "dynmsc_euclid": 1.0,
    "dbscan": 0.9553191640277737,
    "hdbscan": 1.0
   },
   "blobs_d50": {
    "dmep": 1.0,
    "sdps": 1.0,
    "random_search": 1.0,
    "dynmsc_geo": 1.0,
    "kmeanspp_ksel": 1.0,
    "woa_ksel": 1.0,
    "dynmsc_euclid": 1.0,
    "dbscan": 0.9829007848317144,
    "hdbscan": 1.0
   },
   "blobs_d100": {
    "dmep": 1.0,
    "sdps": 1.0,
    "random_search": 1.0,
    "dynmsc_geo": 1.0,
    "kmeanspp_ksel": 1.0,
    "woa_ksel": 1.0,
    "dynmsc_euclid": 1.0,
    "dbscan": 1.0,
    "hdbscan": 1.0
   },
   "blobs_d200": {
    "dmep": 1.0,
    "sdps": 1.0,
    "random_search": 1.0,
    "dynmsc_geo": 1.0,
    "kmeanspp_ksel": 1.0,
    "woa_ksel": 1.0,
    "dynmsc_euclid": 1.0,
    "dbscan": 1.0,
    "hdbscan": 1.0
   }
  },
  "ranks": {
   "dmep": 3.25,
   "sdps": 3.5833333333333335,
   "random_search": 3.4166666666666665,
   "dynmsc_geo": 3.5833333333333335,
   "kmeanspp_ksel": 6.916666666666667,
   "woa_ksel": 6.333333333333333,
   "dynmsc_euclid": 6.0,
   "dbscan": 7.583333333333333,
   "hdbscan": 4.333333333333333
  },
  "friedman_p": 4.427164807310049e-09,
  "nemenyi_cd": 3.468141433102174,
  "beyond_cd_of_ref": [
   "kmeanspp_ksel",
   "dbscan"
  ],
  "complete": [
   "moons_d10",
   "moons_d50",
   "moons_d100",
   "moons_d200",
   "circles_d10",
   "circles_d50",
   "circles_d100",
   "circles_d200",
   "blobs_d10",
   "blobs_d50",
   "blobs_d100",
   "blobs_d200"
  ]
 },
 "time_by_dim": {
  "dmep": {
   "10": 1.5198099099943647,
   "50": 1.4771705250022933,
   "100": 1.590962689006119,
   "200": 1.6419926940070582
  },
  "sdps": {
   "10": 1.9808594290007022,
   "50": 2.001165392000985,
   "100": 2.5278209620009875,
   "200": 2.58626791500501
  },
  "random_search": {
   "10": 1.9064845554967178,
   "50": 1.9559496574911464,
   "100": 2.1480237520045193,
   "200": 2.6255954305052
  },
  "dynmsc_geo": {
   "10": 1.7972910120006418,
   "50": 2.2020366259966977,
   "100": 1.7018513684997743,
   "200": 1.9279808559913363
  },
  "kmeanspp_ksel": {
   "10": 4.1902110784976685,
   "50": 5.930893887500133,
   "100": 11.326765465499193,
   "200": 25.81051881700114
  },
  "woa_ksel": {
   "10": 62.39710795300016,
   "50": 81.2275243229999,
   "100": 90.43602041899999,
   "200": 135.29958063849995
  },
  "dynmsc_euclid": {
   "10": 1.6713288274986553,
   "50": 2.2035038565009017,
   "100": 2.1731489910016535,
   "200": 2.2426903639970988
  },
  "dbscan": {
   "10": 0.07361642399337143,
   "50": 0.09849009000026854,
   "100": 0.17986719599866774,
   "200": 0.4176244259942905
  },
  "hdbscan": {
   "10": 0.05370296799810603,
   "50": 0.24886388499726309,
   "100": 0.5920089690043824,
   "200": 1.7420898490017862
  },
  "dmep_true_k": {
   "10": 1.3787736985104857,
   "50": 1.3929064485055278,
   "100": 1.4875689949985826,
   "200": 1.560295817500446
  },
  "kmeanspp_true_k": {
   "10": 0.02404768349879305,
   "50": 0.041835588999674655,
   "100": 0.06995049499892048,
   "200": 0.1451582285008044
  },
  "fasterpam_true_k": {
   "10": 0.09158059649780625,
   "50": 0.10204786650137976,
   "100": 0.1290431464985886,
   "200": 0.14137974600089365
  },
  "dpc_true_k": {
   "10": 0.14845071000308963,
   "50": 0.13591494399588555,
   "100": 0.1926040969992755,
   "200": 0.2285565990023315
  },
  "woa_true_k": {
   "10": 1.1144522734975908,
   "50": 1.546125574499456,
   "100": 2.2838252620022104,
   "200": 3.7028931164968526
  },
  "spectral_true_k": {
   "10": 0.06717331549953087,
   "50": 0.10050579300150275,
   "100": 0.11153673399894615,
   "200": 0.12000197599991225
  }
 },
 "scaling": {
  "10": {
   "slope": {
    "dmep": 1.09475347434511,
    "kmeanspp_true_k": 0.6789580319559099,
    "fasterpam_true_k": 2.572045150891562
   },
   "knn_share_at_max_n": 0.0926377333548513,
   "max_n": 50000,
   "dmep": {
    "2000": [
     0.9246753640036331,
     4.90234375,
     0.9467023432122049
    ],
    "5000": [
     2.0238269760011462,
     11.90625,
     0.9682496499743474
    ],
    "10000": [
     4.313783577992581,
     26.0546875,
     0.8949054953447286
    ],
    "20000": [
     10.165047443006188,
     66.40234375,
     0.9143141611369168
    ],
    "50000": [
     30.086682359993574,
     165.53125,
     0.9992801152020163
    ]
   }
  },
  "50": {
   "slope": {
    "dmep": 1.200944191924219,
    "kmeanspp_true_k": 0.7174403532689666,
    "fasterpam_true_k": 2.5465584310266203
   },
   "knn_share_at_max_n": 0.3524546577240138,
   "max_n": 50000,
   "dmep": {
    "2000": [
     0.8928664390114136,
     5.85546875,
     1.0
    ],
    "5000": [
     1.9792806820041733,
     14.8046875,
     1.0
    ],
    "10000": [
     4.664750285999617,
     33.1015625,
     0.9972016801630875
    ],
    "20000": [
     11.609123175003333,
     73.99609375,
     0.9978011000538922
    ],
    "50000": [
     40.75169121699582,
     183.71875,
     0.7104409452213185
    ]
   }
  },
  "100": {
   "slope": {
    "dmep": 1.207950713869322,
    "kmeanspp_true_k": 0.9679800953545478,
    "fasterpam_true_k": 2.3023479812186287
   },
   "knn_share_at_max_n": 0.43493426934734547,
   "max_n": 50000,
   "dmep": {
    "2000": [
     0.9319382180110551,
     6.875,
     0.9940060023102052
    ],
    "5000": [
     2.1628552960028173,
     16.046875,
     0.9603920788367475
    ],
    "10000": [
     4.960351356989122,
     35.33203125,
     0.9761416144865501
    ],
    "20000": [
     12.686773269990226,
     84.13671875,
     0.9321868622354108
    ],
    "50000": [
     43.686178514006315,
     193.93359375,
     0.7166581698924972
    ]
   }
  },
  "200": {
   "slope": {
    "dmep": 1.3169483322755218,
    "kmeanspp_true_k": 0.9503795238412257,
    "fasterpam_true_k": 1.7319252281667838
   },
   "knn_share_at_max_n": 0.5484127318642553,
   "max_n": 50000,
   "dmep": {
    "2000": [
     0.8706221379979979,
     8.60546875,
     1.0
    ],
    "5000": [
     2.002112891001161,
     23.16796875,
     1.0
    ],
    "10000": [
     4.477926027000649,
     48.3359375,
     1.0
    ],
    "20000": [
     13.16695284799789,
     102.64453125,
     0.722826267710634
    ],
    "50000": [
     58.88817648201075,
     232.1484375,
     0.8185146815731799
    ]
   }
  }
 }
}
```
