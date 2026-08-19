# This tool is designed to find the best areas for housing development in a city
#
# This can be used by city planners or real estate developers to target areas for new housing
#
# This example will use data for Jersey City, New Jersey
'''
Prior to running this tool, layers were compiled from NJ open data portals and clipped to Jersey City municipal
boundaries
'''
#
# We will identify land parcels that are:
#   Within a 15 minute walk of a transit station (rail transit in JC specifically)
#   Not already developed (covered by a building)
#   Not in a FEMA designated flood zone
#   Not a park or other protected open space (conserved land)
#
'''
Inputs are supplied dynamically via arcpy.GetParameterAsText, so this script can be run as
a Toolbox script inside ArcGIS Pro against different feature classes for other cities or
areas without editing this script. PATH (subway) stations and HBLR (light rail) stations are supplied
as two separate inputs, but at least one transit layer feature must be provided by the user when the tool is run.
'''
#
import arcpy

arcpy.env.overwriteOutput = True

# Dynamic Inputs
UndevelopedParcels_fc    = arcpy.GetParameterAsText(0)  # Undeveloped parcels feature class
TransitLayer1_fc       = arcpy.GetParameterAsText(1)  # Transit stations feature class
TransitLayer2_fc  = arcpy.GetParameterAsText(2)  # Additional transit stations feature class (optional)
FloodZones_fc      = arcpy.GetParameterAsText(3)  # FEMA flood zones feature class
Parks_fc     = arcpy.GetParameterAsText(4)  # Parks feature class

# Set working database as the .gdp from the first layer supplied
arcpy.env.workspace = arcpy.Describe(UndevelopedParcels_fc).path

out_fc = arcpy.GetParameterAsText(5)

arcpy.AddMessage("Starting development suitability analysis...")

# List of transit options supplied to buffer, first is required, second is optional
bufferList = [fc for fc in [TransitLayer1_fc, TransitLayer2_fc] if fc]

#Initialize list of feature classes to be unionized together
unionList = []

#Buffer parameters representing a ~15 minute walk from each transit stop
distanceField = "4000 Feet"
sideType = "FULL"
endType = "ROUND"
dissolveType = "ALL"

for fc in bufferList:
    # Buffer each transit feature class and dissolve any overlapping polygons.
    arcpy.Buffer_analysis(fc, fc + "_Buffer", distanceField, sideType, endType, dissolveType)
    # Add each buffer feature class to a list of feature classes to Union.
    unionList.append(fc + "_Buffer")

# Union buffered transit feature classes into one walkable area (if more than one are given)
if len(unionList) > 1:
    arcpy.Union_analysis(unionList, "TransitWalkBuffer")
else:
    arcpy.CopyFeatures_management(unionList[0], "TransitWalkBuffer")

# Clip undeveloped parcels to the walkable transit buffer areas
arcpy.Clip_analysis(UndevelopedParcels_fc, "TransitWalkBuffer", "WalkableParcels")

# Select FEMA flood zones to exclude
# where clause is based on standard FEMA nomenclature for all U.S. flood hazard zones
arcpy.Select_analysis(FloodZones_fc, "HighRiskFlood", "SFHA_TF = 'T'")

# Erase the excluded layers from the walkable parcels.
arcpy.Erase_analysis("WalkableParcels", "HighRiskFlood", "ErasedFlood")
arcpy.Erase_analysis("ErasedFlood", Parks_fc,"ErasedParks")
currentFC = "ErasedParks"

# Copy the final result to the requested output feature class
arcpy.CopyFeatures_management(currentFC, out_fc)

# Generate the number of how many parcels qualified as suitable for development
count = arcpy.GetCount_management(out_fc)
arcpy.AddMessage(str(count) + " parcels meet suitability criteria.")