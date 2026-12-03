# Patients Location (Thai Localization) (`l10n_th_ni_patient_address`)

## Purpose

Thai address lookup for patients and smart-card logs. The patient form picks the address
from the Thai sub-district list of `l10n_th_base_address` (one row per sub-district and
postcode).

## Main Components

- `res.city`: a Thai row reads `ต.X, อ.Y, province, postcode (area)`. Search matches
  every word against name, province, postcode and area; `/1234` searches a district code
  and `/123456` a sub-district code.
- `ni.patient`: picking the city fills sub-district (`street2`), district (`city`),
  postcode, province and country.
- `ni.patient.smartcard`: the card's sub-district and district find the city (`city_id`,
  `state_id`, `country_id`), and **Write to Patient** writes the address to the patient.

## Views

- Patient form: one **Search for Address** field (`city_id`) instead of the free-text
  sub-district, district, province, postcode and country.
- Smart-card form: the city, province and country found from the card.

## Dependencies

- `l10n_th_ni_patient`
- `l10n_th_base_address`

## Notes

- Until 16.0 the address came from OCA `l10n_th_base_location` (`zip_id`). From 17.0 it
  is `city_id`; partners keep their address through the `l10n_th_base_address` migration
  hooks (D13 on nirun-life/nirun#202).
- A card does not carry the postcode: for a sub-district with two postcodes the card
  picks the first one; change it on the patient if needed.

## Verification

- Tests: `tests/test_patient_address.py` covers the display name, word, postcode and
  code search, the patient address, and the card address for a province and for Bangkok.
- Manual: search an address by sub-district, district or postcode on a patient; read a
  test card string and write it to the patient.
