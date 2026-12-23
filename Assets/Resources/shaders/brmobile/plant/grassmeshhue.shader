Shader "BRMobile/Plant/GrassMeshHue" {
	Properties {
		_MainTex ("Texture", 2D) = "white" {}
		_LightTex ("Light Map", 2D) = "white" {}
		_UVOffSet ("LightMap UV Off Set", Range(0, 1)) = 0.00049188
		[Header(XY StaticBlockTiling ZW CloudShadowTiling)] _NoiseTex ("Noise Map", 2D) = "white" {}
		_NoiseMin ("Noise Min Threshold", Range(0, 1)) = 0.1
		_NoiseMax ("Noise Max Threshold", Range(0, 1)) = 0.5
		_GrassTopStrength ("GrassTopStrength", Range(0, 3)) = 1
		[Header(Cloud Ctrl)] _CloudShadowSpeed ("Cloud Shadow Speed", Range(-0.5, 0.5)) = 0.1
		_CloudShadowStrength ("Cloud Shadow Strength", Range(0, 2)) = 2
		_SkyStrength ("Sky Strength", Range(0, 4)) = 1
		[Header(Grass Messy)] _Color1 ("Block Color 1", Vector) = (1,1,1,1)
		_Color2 ("Block Color 2", Vector) = (1,1,1,1)
		_Cutoff ("Cut Off", Range(0, 1)) = 0.5
		[Header(Color UV)] [MaterialToggle(ENABLE_COLORUV)] _EnableColorUV ("Enable Color UV?", Float) = 0
		[Header(Grass System)] [MaterialToggle(ENABLE_GRASS_SYSTEM)] _EnableGrassSys ("Enable Grass System?", Float) = 1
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