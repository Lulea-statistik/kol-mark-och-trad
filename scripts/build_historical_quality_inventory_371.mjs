import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const dir=path.join(root,'docs','data');
const sources={
  "bio": "paired_biomass_product_strata_344.json",
  "robust": "biomass_source_robustness_341.json",
  "coverage": "biomass_coverage_nmd2018_2010_2018.json",
  "vintage": "slu_vintage_common_grid_353.json",
  "volume": "historical_volume_coverage_360.json",
  "missing2005": "biomass_2005_source_access_281.json",
  "basal": "basal_locked_full_source_324.json",
  "species": "species_stability_2005_2010.json",
  "harvest": "biomass_harvest_2003_2018_349.json",
  "decision": "historical_model_decision_363.json"
};
function build(s,files){
 const cls=p=>p===null||!Number.isFinite(p)?null:Math.abs(p)<=10?"A":Math.abs(p)<=20?"B":Math.abs(p)<=35?"C":"D";
 const pct=(v,d)=>d>0?100*v/d:null;
 const metric=(m,min=0)=>{let level=pct(m.mean_SLU2015_tTS_ha-m.mean_SGD2_tTS_ha,m.mean_SGD2_tTS_ha),local=pct(m.mean_absolute_product_difference_tTS_ha_not_field_MAE,m.mean_SGD2_tTS_ha);return {n:m.n,area_ha:m.area_ha,mean_2015:m.mean_SLU2015_tTS_ha,mean_2018:m.mean_SGD2_tTS_ha,level_pct:level,level_class:m.n>=min?cls(level):null,absolute_difference_tTS_ha:m.mean_absolute_product_difference_tTS_ha_not_field_MAE,normalized_absolute_difference_pct:local,local_class:m.n>=min?cls(local):null,rmse_product_difference:m.root_mean_square_product_difference_tTS_ha_not_field_RMSE,field_error_class:"E"}};
 const overall=metric(s.bio.overall), byStratum={};
 for(const k of ["age2010_model","biomass2015","block","block_age2010_model"]){byStratum[k]=s.bio.strata[k].map(({code,metric:m})=>({code,label:(k==="age2010_model"?s.bio.age_class_labels[code]:k==="biomass2015"?s.bio.biomass2015_class_labels[code]:code),...metric(m,1000)}));}
 const classArea={};for(const k of ["level_class","local_class"]){classArea[k]={};for(const row of byStratum.block){const key=row[k]??"unclassified_small_block";classArea[k][key]=(classArea[k][key]??0)+row.area_ha;}}
 if(byStratum.block.reduce((a,b)=>a+b.n,0)!==overall.n)throw Error("Block population mismatch");
 const forestGroups=s.coverage.groups.filter(x=>["Skog på våtmark","Skog utanför våtmark","Temporärt ej skog"].includes(x.group)).map(g=>({group:g.group,n:g.common_cells,area_ha:g.common_cells*s.coverage.area_ha_per_cell,totals_tTS:g.common_tonnes_TS,level_differences:[2010,2015].map(y=>{const p=pct(g.common_tonnes_TS[y]-g.common_tonnes_TS[2018],g.common_tonnes_TS[2018]);return {year:y,pct:p,class:cls(p),field_error_class:"E"}})}));
 const height=s.vintage.source_pair_diagnostics.height2015_vs_heightSGD2;
 const hd=pct(height.mean_first_raw-height.mean_second_raw,height.mean_second_raw),ha=pct(height.mean_absolute_model_product_difference_raw_not_field_MAE,height.mean_second_raw);
 const c=s.robust.source_validity_and_cross_product_disagreement;
 const historicalPairs=Object.entries(s.vintage.source_pair_diagnostics).filter(([k])=>k.startsWith("vol")||k.startsWith("age")).map(([k,v])=>({pair:k,n:v.n_same_cells,first_mean_raw:v.mean_first_raw,second_mean_raw:v.mean_second_raw,mean_absolute_difference_raw:v.mean_absolute_model_product_difference_raw_not_field_MAE,correlation:v.pearson_model_products_not_accuracy,field_error_class:"E"}));
 const sp=s.species.dominance_stability.age_2005_20_plus_age_consistent;
 return {status:"DIAGNOSTIC_AGREEMENT_CLASSES_NOT_FIELD_ERROR_OR_CONFIDENCE_INTERVAL_371",analysis_crs:"EPSG:3006",cell_size_m:25,source_files:files,classes:{A:"0–10%",B:">10–20%",C:">20–35%",D:">35%",E:"field accuracy unverified"},class_thresholds_provisional:true,denominator:"2018 paired mean, not individual cell percent",min_cells_for_stratum_class:1000,field_error_calibrated:false,biomass_2015_2018:{overall,by_stratum:byStratum,area_by_block_class_ha:classArea},biomass_2010_2015_vs_2018_other_population:forestGroups,coverage:{strict_2018_forest_cells:c.original_strict_NMD2018_forest_cells,valid_2015_cells:c.original_SLU2015_valid_cells_in_strict_NMD2018_forest,valid_2018_cells:c.original_SGD2_valid_cells_in_strict_NMD2018_forest,locked_2010_valid_cells:c["2010_model_product_reference_valid_on_locked_cells"],locked_2010_missing_cells:c["2010_model_product_reference_missing_on_locked_cells"],locked_biomass_cells:c.locked_same_cell_stand_without_registered_2003_2018_harvest},height_2015_vs_2018:{n:height.n_same_cells,level_pct:hd,local_pct:ha,level_class:cls(hd),local_class:cls(ha),raw_scale_equivalence_not_certified:true,field_error_class:"E"},height_2000_raw_scale_suspect:s.vintage.height_2000_2015_SGD2_source_unit_scale_mismatch_suspected,historical_age_volume_non2018_pairs:historicalPairs,historical_volume_coverage:s.volume.rows.map(r=>({year:r.year,scenario:r.scenario,valid_area_ha:r.valid_area_ha,area_ha:r.area_ha,coverage_fraction:r.volume_coverage_fraction,field_error_class:"E"})),species_2005_2010:{eligible_cells:sp.eligible_cells,same_class_fraction:sp.same_dominant_class_fraction,not_2018_reference:true,field_error_class:"E"},basal_2018:{valid_cells:s.basal.exact_same_cell_counts.G_valid,locked_cells:s.basal.locked_forest_cells,valid_coverage_pct:s.basal.exact_same_cell_counts.G_valid_coverage_percent,unit_verified:s.basal.G_units_and_scale_fully_certified_as_m2_per_ha,older_paired_comparison_available_in_inventory:false,field_error_class:"E"},biomass_2005:{direct_source_status:s.missing2005.status,field_error_class:"E"},harvest:{source_year_start:s.harvest.analysis_start_year,source_year_end:s.harvest.analysis_end_year,locked_no_registered_harvest:s.harvest.fixed_unharvested_2003_2018_A0_A2_cells,joint_valid_later_registered_harvest:s.harvest.joint_valid_later_registered_harvest_cells,joint_valid_undated:s.harvest.joint_valid_undated_harvest_cells,annual_2003_central:s.harvest.annual.filter(r=>r.target_year===2003).map(r=>({anchor:r.source_anchor,cut_cells:r.registered_later_cut_cells,cut_area_ha:r.registered_later_cut_area_ha,proxy_increment_tTS:r.scenarios.central.increment_from_cut_cell_proxy_tTS_not_observed,proxy_fraction_of_total:r.scenarios.central.fraction_of_proxy_in_illustrative_total})),historical_forest_mask_verified:!s.harvest.historical_2003_forest_mask_not_independently_verified,measured_removed_biomass:false,latest_model_unchanged:s.decision.decision.keep_V3_unchanged},physical_model_changed:false};
}
const s=Object.fromEntries(Object.entries(sources).map(([k,v])=>[k,JSON.parse(fs.readFileSync(path.join(dir,v),'utf8'))]));
const report=JSON.stringify(build(s,sources),null,2)+'\n';
const target=path.join(dir,'historical_quality_inventory_371.json');
if(process.argv.includes('--check')){if(fs.readFileSync(target,'utf8')!==report)throw Error('Generated data mismatch');console.log('PASS: inventory reproducible');} else fs.writeFileSync(target,report);
