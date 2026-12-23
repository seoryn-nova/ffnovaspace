Shader "BRMobile/Lobby/Bumped Specular (Custom Lightmap)" {
	Properties {
		_MainTex ("Base (RGB) Gloss (A)", 2D) = "white" {}
		_DiffuseIntensity ("Diffuse Intensity", Range(0, 10)) = 1
		_BumpMap ("Normalmap", 2D) = "bump" {}
		_Shininess ("Shininess", Range(0.03, 1)) = 0.078125
		_SpecularColor ("Specular Color (RGBA)", Vector) = (1,1,1,1)
		_SpecularReflectionMask ("Mask (r: specular, g: reflection, b:emission)", 2D) = "white" {}
		_EmissionIntensity ("Emission Intensity", Range(0, 4)) = 1
		_SpecularIntensity ("Specular Intensity", Range(0, 10)) = 1
		_Lightmap ("Lightmap", 2D) = "white" {}
		_LightMapIntensity ("LightMapIntensity", Range(0, 10)) = 1
		_LightMapColor ("LightMapColor", Vector) = (1,1,1,1)
		_CubeTex ("Reflection", Cube) = "_Skybox" {}
		_ReflectIntensity ("Reflect Intensity", Range(0, 1)) = 0.5
		_AmbientIntensity ("Ambient Intensity", Range(0, 1)) = 0
	}
	//DummyShaderTextExporter
	SubShader{
		Tags { "RenderType"="Opaque" }
		LOD 200

		Pass
		{
			HLSLPROGRAM
			#pragma vertex vert
			#pragma fragment frag

			float4x4 unity_ObjectToWorld;
			float4x4 unity_MatrixVP;
			float4 _MainTex_ST;

			struct Vertex_Stage_Input
			{
				float4 pos : POSITION;
				float2 uv : TEXCOORD0;
			};

			struct Vertex_Stage_Output
			{
				float2 uv : TEXCOORD0;
				float4 pos : SV_POSITION;
			};

			Vertex_Stage_Output vert(Vertex_Stage_Input input)
			{
				Vertex_Stage_Output output;
				output.uv = (input.uv.xy * _MainTex_ST.xy) + _MainTex_ST.zw;
				output.pos = mul(unity_MatrixVP, mul(unity_ObjectToWorld, input.pos));
				return output;
			}

			Texture2D<float4> _MainTex;
			SamplerState sampler_MainTex;

			struct Fragment_Stage_Input
			{
				float2 uv : TEXCOORD0;
			};

			float4 frag(Fragment_Stage_Input input) : SV_TARGET
			{
				return _MainTex.Sample(sampler_MainTex, input.uv.xy);
			}

			ENDHLSL
		}
	}
}