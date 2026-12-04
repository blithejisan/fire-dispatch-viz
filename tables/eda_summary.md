# Stage 1 EDA summary

Descriptive tables for the cleaned calls; no plots or statistical tests.

## Shape

6766 rows x 25 columns

## Dtypes

```text
             column          dtype
            call_id            str
      call_datetime datetime64[us]
               city            str
               ward            str
        socio_class            str
      incident_type            str
           severity            str
                lat        float64
                lon        float64
   assigned_station            str
station_distance_km        float64
 dispatch_delay_min        float64
    travel_time_min        float64
  response_time_min        float64
         units_sent          int64
          unit_type            str
          personnel          int64
   water_tanks_used          int64
     unit_available           bool
               year          int64
              month          int64
               hour          int64
            weekday            str
   severity_imputed           bool
dispatch_delay_norm        float64
```

## Numeric columns: describe()

```text
             column  count     mean    std      min      25%      50%      75%      max
                lat 6766.0   23.741  0.056   23.619   23.716   23.722   23.783   23.883
                lon 6766.0   90.419  0.053   90.351   90.373   90.405   90.474   90.520
station_distance_km 6766.0    3.850  3.140    0.015    0.762    3.842    5.478   19.189
 dispatch_delay_min 6766.0    8.308  2.326    1.000    6.680    8.240    9.920   15.460
    travel_time_min 6766.0   15.349  9.752    2.000    7.630   14.280   21.640   57.830
  response_time_min 6766.0   23.656 10.122    3.500   15.662   22.650   30.188   69.660
         units_sent 6766.0    1.965  0.964    1.000    1.000    2.000    3.000    4.000
          personnel 6766.0    8.861  4.849    3.000    5.000    8.000   12.000   24.000
   water_tanks_used 6766.0    1.310  1.278    0.000    0.000    1.000    2.000    9.000
               year 6766.0 2023.986  0.813 2023.000 2023.000 2024.000 2025.000 2025.000
              month 6766.0    6.252  3.609    1.000    3.000    6.000   10.000   12.000
               hour 6766.0   11.549  6.952    0.000    6.000   11.000   18.000   23.000
dispatch_delay_norm 6766.0    0.505  0.161    0.000    0.393    0.501    0.617    1.000
```

## Calls per city

```text
       city  calls
      Dhaka   5204
Narayanganj   1562
```

## Calls per ward

```text
             ward  calls
          Gulshan    217
        Dhanmondi    313
           Mirpur    491
           Uttara    354
      Mohammadpur    397
          Lalbagh    732
            Demra    690
    Kamrangirchar    787
           Korail    769
            Badda    454
Narayanganj Sadar    376
      Siddhirganj    754
         Fatullah    432
```

## Calls per station

```text
    station  calls
   Fulbaria    975
     Mirpur   1136
    Tejgaon   1461
     Uttara    443
      Demra    672
  Postogola    791
Narayanganj    531
Siddhirganj    757
```

## Severity counts

```text
severity  calls
     Low   1422
  Medium   2529
    High   1767
Critical   1048
```

## Response time by socioeconomic class (minutes)

```text
socio_class  mean  median
       High 23.39   22.59
        Low 25.37   24.42
     Middle 21.16   20.22
```

## Response time by city (minutes)

```text
       city  mean  median
      Dhaka 24.74   23.88
Narayanganj 20.05   18.47
```

## Top incident types

```text
           incident_type  calls
electrical short-circuit   1227
                 kitchen   1170
              slum/bosti   1070
                   other    867
                gas leak    725
                 vehicle    642
         garment factory    532
  textile/dyeing factory    292
      chemical/warehouse    241
```
