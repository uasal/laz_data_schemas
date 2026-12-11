import typing
import yaml
import os
import jsonschema
from jsonschema import validate, RefResolver, ValidationError
from importlib.resources import files
import numpy as np

class DQMaskSchemas:
    """
    This class contains the definitions for the image interfaces,
    for the coronograph science camera

    In all cases, efforts have been made to follow the FITS standard
    (https://fits.gsfc.nasa.gov/standard40/fits_standard40aa-le.pdf).

    Units shall be consistent with AstroPy units.

    """

    RESOURCE_PACKAGE = 'laz_data_schemas.schemas'
    REFERENCE_FILE = 'reference_schema.yaml'
    IMAGE_FILE = 'dqmask_image_schema.yaml'

    def get_dqmask_meta_schema(self) -> dict[str, typing.Any]:
        """
        Defines the metadata (fits headers) associated with all data.

        Returns:
        -------
        dq_dict : dictionary
          Schema converted to dictionary
        """
        try:
            # Get the path object for the reference file
            schema_path = files(self.RESOURCE_PACKAGE) / self.REFERENCE_FILE
            
            # Use the Path object for opening the file
            with open(schema_path, 'r') as file:
                schema_yaml = yaml.safe_load(file)
        except FileNotFoundError:
            # ... (error handling)
            print(f"Error: The resource '{self.RESOURCE_PACKAGE}/{self.REFERENCE_FILE}' was not found.")
            return {}, None
        
        # Convert the yaml information in a dictionary. Set up values and descriptions and default
        # values. 
        meta_dict = {}
        main_properties = schema_yaml.get('properties', {})
        # Loop over top-level properties defined in the schema
        for key, values in main_properties.items():
            # Check if the property has a nested 'properties' dictionary
            if 'properties' in values:
                meta_dict[key] = {}
                sub_properties = values['properties']

                # Extract 'value' and 'description' properties
                value_info = sub_properties.get('value', {})
                desc_info = sub_properties.get('description', {})

                # Extract default value, if it exists
                if 'default' in value_info:
                    meta_dict[key]['value'] = value_info['default']
                elif 'type' in value_info:
                    # If no default, use the type to provide a placeholder
                    meta_dict[key]['value'] = f"<{value_info['type']}>"
                else:
                    meta_dict[key]['value'] = None
                
                # Extract description
                meta_dict[key]['description'] = desc_info.get('default', '')


        return meta_dict


    def validate_meta_schema(self, data_dict):
        """
        Validate a dictionary against a schema 

        Parameters
        ----------
        data_dict : `dict`
        Dictionary containing information to be validated.
        
        Raises
        ------
        ValidationError:
        If proposed validation file is not compatible with the schema.
        Returns
        -------
        output : `boolean`
        True if successful.
        """
        try:
            # Get the path object for the reference file
            schema_path = files(self.RESOURCE_PACKAGE) / self.REFERENCE_FILE
            
            # Use the Path object for opening the file
            with open(schema_path, 'r') as file:
                schema = yaml.safe_load(file)

        except FileNotFoundError:
            # ... (error handling)
            print(f"Error: The resource '{self.RESOURCE_PACKAGE}/{self.REFERENCE_FILE}' was not found.")
            return {}, None

        
        try:
            jsonschema.validate(instance=data_dict, schema=schema)
            return True
        except jsonschema.exceptions.ValidationError as err:
            print("Data is not valid against the DQ meta Schema.")
            print("Validation Error:", err.message)
            return False
        except Exception as e:
            print("An unexpected error occurred during validation.")
            print("Error:", e)
            return False


    
    def get_dqmask_image_schema(self) -> dict[str, typing.Any]:
        """
        Definites the metadata (fits headers) associated with dqmask image
        for the esc instrument


        Return:
        -------
        image_dict : dictionary
          schema converted into a dictionary


        """
        try:
            # Get the path object for the image file
            schema_path = files(self.RESOURCE_PACKAGE) / self.IMAGE_FILE
            
            # Use the Path object for opening the file
            with open(schema_path, 'r') as file:
                schema_yaml = yaml.safe_load(file)
        except FileNotFoundError:
            # ... (error handling)
            print(f"Error: The resource '{self.RESOURCE_PACKAGE}/{self.IMAGE_FILE}' was not found.")
            return {}, None
        

        image_dict = {}
        mask_schema = None
        
        # Loop over properties defined in the schema to extract default values
        # set any defaults defined in schema.
        # loop over the level 1 schema
        main_properties = schema_yaml.get('properties', {})

        for key,values in main_properties.items():
            if key == 'mask':
                mask_schema = values.get('items', values)
            else:
                # Check if the 'properties' key exists and contains a 'value' key
                if 'properties' in values and 'value' in values['properties']:
                    # Now the print statement will be reached
                    #print('Value', values['properties']['value']) 
                
                    # Build model dictionary
                    item = {}
                    item['value'] = values['properties'].get('value')
                    item['description'] = values.get('description', '')
                    image_dict[key] = item        

        image_dict['mask'] = mask_schema
        return image_dict

    
    def validate_dqmask_image_schema(self, data_dict):
        """
        Validate a dictionary against a schema, including external references. 

        Parameters
        ----------
        data_dict : `dict`
          Dictionary containing information to be validated.

        Raises
        ------
        ValidationError:
        If proposed validation file is not compatible with the schema.
        Returns
        -------
        output : `boolean`
        True if successful.
        """

        try:
            # Get the path object for the reference file
            schema_path = files(self.RESOURCE_PACKAGE) / self.REFERENCE_FILE
            
            # Use the Path object for opening the file
            with open(schema_path, 'r') as file:
                meta_schema = yaml.safe_load(file)
        except FileNotFoundError:
            print(f"Error: The resource '{self.RESOURCE_PACKAGE}/{self.REFERENCE_FILE}' was not found.")
            return False
            #return {}, None

        try:
            # Get the path object for theimage file
            schema_path = files(self.RESOURCE_PACKAGE) / self.IMAGE_FILE
            
            # Use the Path object for opening the file
            with open(schema_path, 'r') as file:
                main_schema = yaml.safe_load(file)
        except FileNotFoundError:
            print(f"Error: The resource '{self.RESOURCE_PACKAGE}/{self.IMAGE_FILE}' was not found.")
            #return {}, None
            return False

        # meta data validation 
        valid = self.validate_meta_schema(data_dict['meta'])
        if valid is False:
            print('DQMask meta data did not validate')
            return False

        # JSON Schema Validation with Resolver
        resolver = RefResolver(
            base_uri='dqmask_image_schema.yaml',  # The base URI of the main schema
            referrer=main_schema,
            store={'reference.yaml': meta_schema}  # The store holds the content of the external schema
        )
        try:
            # Use the resolver during validation
            validate(instance=data_dict, schema=main_schema, resolver=resolver)
            #return True 
        except ValidationError as e:
            print(f"Validation of Image1 failed. Error: {e.message} ")
            return False

        
        mask = data_dict.get('mask')
    
        if mask is None:
            print("Validation Error: 'mask' field is missing.")
            return False

        # Ensure mask is a numpy array
        if not isinstance(mask, np.ndarray):
            mask = np.asarray(mask)

        # Validate 2D dimensions
        if mask.ndim != 2:
            print(f"Validation Error: Mask must be 2D, got {mask.ndim}D array.")
            return False

        # Validate mask shape matches NAXIS1 and NAXIS2 values
        expected_x = data_dict.get('NAXIS1', {}).get('value')
        expected_y = data_dict.get('NAXIS2', {}).get('value')
        if expected_x is not None and expected_y is not None:
            if mask.shape != (expected_y, expected_x):
                print(f"Validation Error: Mask shape {mask.shape} does not match NAXIS dimensions ({expected_y}, {expected_x}).")
                return False

        # Validate numeric type
        if not np.issubdtype(mask.dtype, np.number):
            print(f"Validation Error: Mask data type must be numeric, got {mask.dtype}.")
            return False

        # Return True ONLY after passing BOTH JSON schema and NumPy checks
        return True

        
    def get_dqmask_schema(self) -> dict[str, typing.Any]:        
        """
        """
        meta_dict = self.get_dqmask_meta_schema()
        image_dict = self.get_dqmask_image_schema()

        dqmask = {}
        dqmask['meta'] = meta_dict
        dqmask['image'] = image_dict
        return dqmask
